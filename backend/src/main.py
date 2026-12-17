"""FastAPI Server for OnisAgent Backend.

Provides production-ready RESTful endpoints connecting:
- Kev Decision Model (Fast Path sub-10ms classification)
- Slot Validator & Multi-turn Session Manager (Clarification Engine)
- Decimal Tools (100% precision financial calculator)
- Full API for Flutter Web and Mobile clients
"""

from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import logging
from pathlib import Path
import re
import time
import unicodedata
import os
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import httpx
import joblib
import numpy as np
import redis
from pydantic import BaseModel, Field
from redis.exceptions import RedisError
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from src.agents.ollama_client import ollama_client
from src.agents.database_tools import TOOL_DEFINITIONS, execute_database_tool
from src.agents.prompts import RAG_AGENT_PROMPT
from src.agents.rag_retriever import get_intent_retriever
from src.engine.response_templates import (
    format_currency,
    template_finance_split_bill,
    template_system_help,
    template_task_create,
    template_task_complete,
)
from src.engine.session_manager import SessionManager
from src.config import load_settings
from src.engine.slot_validator import SlotValidator
from src.engine.expanded_intents import EXPANDED_READ_ONLY_INTENTS, execute_expanded_intent
from src.engine.intent_100 import NEW_100_INTENTS, execute_intent_100
from src.database.domain_storage import DomainStorage
from src.schemas.base import ExecutionStatus
from src.tools.calculator import calculate_loan_amortization
from src.database import postgres
from src.models import auth_models, domain_models  # noqa: F401 - register SQLAlchemy tables
from src.models.kev.intent_rules_100 import resolve_100_intent
from src.api_auth import router as auth_router
from src.models.auth_models import AuthUser
from src.security import verify_access_token
from src.utils.vietnamese_normalizer import (
    normalize_money_for_slots,
    normalize_vietnamese_text,
    resolve_relative_deadline,
)
import jwt

# ----------------- CONSTANTS & PATHS -----------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_MODEL = PROJECT_ROOT / "models" / "checkpoints" / "kev" / "kev_intent_model.joblib"
_EXPANDED_MODEL = PROJECT_ROOT / "models" / "checkpoints" / "kev" / "kev_intent_model_query_delete_111_aug3.joblib"
_configured_model = os.getenv("KEV_MODEL_PATH", "").strip()
MODEL_PATH = (
    Path(_configured_model).expanduser().resolve()
    if _configured_model else (_EXPANDED_MODEL if _EXPANDED_MODEL.exists() else _DEFAULT_MODEL)
)
CONFIDENCE_THRESHOLD = 0.75
logger = logging.getLogger(__name__)


def _looks_like_task_today_query(text: str) -> bool:
    """Guard common ASR/typo variants before intent classification."""
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    folded = re.sub(r"đ", "d", folded)
    folded = re.sub(r"\s+", " ", folded).strip()
    if "lap ke hoach" in folded or "len ke hoach" in folded or "sap xep" in folded or "toi uu hoa thoi gian" in folded:
        return False
    if any(term in folded for term in ("den han", "sap toi han", "deadline sap toi", "qua han", "bi lo", "cuoi tuan", "tuan nay")):
        return False
    has_task_noun = any(term in folded for term in ("viec", "cong viec", "task", "lich"))
    has_query_marker = any(
        marker in folded
        for marker in ("hom nay", "nay", "co viec", "co task", "liet ke", "xem viec")
    )
    has_create_marker = any(
        marker in folded
        for marker in ("tao", "them", "nhac toi", "ghi chu", "dat lich", "len lich")
    )
    return has_task_noun and has_query_marker and not has_create_marker


def _looks_like_task_plan(text: str) -> bool:
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    folded = re.sub(r"đ", "d", folded)
    if "ma tran eisenhower" in folded and any(term in folded for term in ("cach", "huong dan", "chi cho")):
        return False
    return any(term in folded for term in ("lap ke hoach", "len ke hoach", "sap xep thu tu", "toi uu hoa thoi gian", "ke hoach lam viec"))


def _looks_like_cross_plan(text: str) -> bool:
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    folded = re.sub(r"đ", "d", folded)
    return _looks_like_task_plan(text) and any(
        term in folded for term in ("tiec", "du lich", "offline", "su kien", "to chuc")
    )


def _looks_like_budget_plan(text: str) -> bool:
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    folded = re.sub(r"đ", "d", folded)
    return "ngan sach" in folded and not _looks_like_cross_plan(text)


def _looks_like_budget_query(text: str) -> bool:
    """Keep questions about an existing budget away from the planning writer."""
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    folded = re.sub(r"đ", "d", folded)
    budget_terms = ("ngan sach", "han muc", "gioi han chi tieu")
    query_terms = ("bao nhieu", "xem", "cho biet", "con bao", "hien tai", "da dat", "dang co", "gom nhung")
    return any(term in folded for term in budget_terms) and any(term in folded for term in query_terms)


def _looks_like_greeting_summary(text: str) -> bool:
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    folded = re.sub(r"đ", "d", folded)
    has_greeting = any(term in folded for term in ("chao", "hello", "xin chao", "buoi sang"))
    has_summary = any(term in folded for term in ("tom tat", "diem tin", "tong quan", "tinh hinh"))
    return has_greeting and (has_summary or "bao nhieu tien" in folded or "bao nhieu task" in folded)


def _task_due_datetime(task: dict[str, Any]) -> datetime | None:
    value = task.get("deadline") or task.get("due_date")
    if not value:
        return None
    try:
        due = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return due.replace(tzinfo=timezone.utc) if due.tzinfo is None else due.astimezone(timezone.utc)


# ----------------- IN-MEMORY APPLICATION STATE -----------------
class AppState:
    kev_model: Any = None
    session_manager: SessionManager = SessionManager()
    redis_client: redis.Redis | None = None
    supported_intents: list[str] = []


state = AppState()
storage = DomainStorage()
# Production API calls must be associated with a real authenticated account.
# Tests that exercise unauthenticated legacy endpoints explicitly override this
# module flag in their isolated fixture.
AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "true").casefold() == "true"


def create_redis_session_manager() -> tuple[SessionManager, redis.Redis]:
    """Create and verify the required Redis session store."""
    settings = load_settings()
    client = redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )
    try:
        client.ping()
    except RedisError as exc:
        client.close()
        raise RuntimeError(f"Redis session store is unavailable at {settings.redis_url}.") from exc
    return SessionManager(client, ttl_seconds=settings.redis_session_ttl_seconds), client


def load_kev_model() -> Any:
    """Load trained Kev Intent Classification pipeline."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Kev model checkpoint not found at {MODEL_PATH}. "
            "Please train the model first with scripts/training/train_kev_local.py."
        )
    return joblib.load(MODEL_PATH)


def get_kev_model() -> Any:
    """Return loaded model or lazy-load if not initialized."""
    if state.kev_model is None:
        try:
            state.kev_model = load_kev_model()
            state.supported_intents = sorted(list(state.kev_model.classes_))
        except Exception:
            state.kev_model = None
            state.supported_intents = []
    return state.kev_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    state.session_manager, state.redis_client = create_redis_session_manager()
    print("🧠 [Session] Redis chat context and slot state are ready.")
    try:
        postgres.init_db()
        print("🗄️ [Database] PostgreSQL schema is ready.")
    except Exception as exc:
        # Keep health endpoints available so an operator can see the database
        # failure instead of masking it with an import/startup error.
        print(f"⚠️ [Database Warning] Could not initialize authentication schema: {exc}")
    try:
        state.kev_model = load_kev_model()
        state.supported_intents = sorted(list(state.kev_model.classes_))
        print(f"🚀 [Kev Fast Path] Model loaded: {len(state.supported_intents)} intents ready.")
    except Exception as exc:
        print(f"⚠️ [Startup Warning] Could not load Kev checkpoint: {exc}")
        state.kev_model = None
        state.supported_intents = []
    try:
        yield
    finally:
        if state.redis_client is not None:
            state.redis_client.close()
        state.redis_client = None
        state.session_manager = SessionManager()
        print("🛑 OnisAgent FastAPI server shutting down.")


# ----------------- FASTAPI APP SETUP -----------------
app = FastAPI(
    title="OnisAgent Backend Core API",
    version="1.0.0",
    description="Cognitive Multi-turn API with Kev Fast Path & Ollama Reasoning",
    lifespan=lifespan,
)

# Enable CORS for Flutter Web / Mobile clients / Localhost
origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://localhost:5000",
    "http://127.0.0.1",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:5000",
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)


# ----------------- SCHEMAS -----------------
def parse_slots_from_text(
    text: str,
    intent: str,
    *,
    current_date: date | None = None,
) -> dict[str, Any]:
    """Helper heuristic slot extractor for common Vietnamese utterances."""
    slots: dict[str, Any] = {}
    text = normalize_money_for_slots(text)
    lower = text.lower()
    user_note = re.sub(
        r"^(?:(?:onis|trợ lý)\s*(?:ơi)?[,!:]?\s*)?(?:(?:ghi giùm|nhắc nè|note lại|làm ơn|bạn giúp mình)\s*[:,]?\s*)?",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    finance_note = re.sub(
        r"^(?:chi|mua|thanh toán|trả tiền|đã trả|vừa trả|mới trả(?: tiền)?|thay|thanh toán cho)\s*",
        "",
        user_note,
        flags=re.IGNORECASE,
    )
    finance_note = re.sub(r"\b\d+(?:[.,]\d+)?\b", " ", finance_note)
    finance_note = re.sub(r"\b(?:giùm|với|nhé|nha|nè|giúp mình|hết)\b", " ", finance_note, flags=re.IGNORECASE)
    finance_note = re.sub(r"\s+", " ", finance_note).strip(" .,:;?!")

    # 1. Amount extraction (e.g., 45k, 45.000, 2 củ, 5 lít, 2 xị, 1tr, 500 ngàn)
    match_k = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(?:k\b|nghìn\b|ngàn\b|d\b|đ\b|vnd\b)", lower)
    match_cu = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(?:củ\b|triệu\b|tr\b)", lower)
    match_xi = re.search(r"\b(\d+(?:[.,]\d+)?)\s*xị\b", lower)
    match_lit = re.search(r"\b(\d+(?:[.,]\d+)?)\s*lít\b", lower)
    match_num = re.search(r"\b(\d{4,})\b", lower)

    if match_k:
        slots["amount"] = Decimal(match_k.group(1).replace(",", ".")) * 1000
    elif match_cu:
        slots["amount"] = Decimal(match_cu.group(1).replace(",", ".")) * 1_000_000
    elif match_xi:
        slots["amount"] = Decimal(match_xi.group(1).replace(",", ".")) * 100_000
    elif match_lit:
        slots["amount"] = Decimal(match_lit.group(1).replace(",", ".")) * 100_000
    elif match_num:
        slots["amount"] = Decimal(match_num.group(1))

    if slots.get("amount") is not None:
        if "loan_installment_plan" in intent or "loan.calculate" in intent:
            slots["principal"] = slots["amount"]
        elif "savings_goal" in intent or "savings.create" in intent:
            slots["target_amount"] = slots["amount"]
        elif "budget_plan" in intent or "update_budget" in intent:
            slots["limit_amount"] = slots["amount"]
        elif "cross.plan_expense_task" in intent:
            slots["budget"] = slots["amount"]

    term_match = re.search(r"\b(\d+)\s*(?:tháng|thang|thg)\b", lower)
    year_match = re.search(r"\b(\d+)\s*(?:năm|nam|year)\b", lower)
    if "loan" in intent or "installment" in intent:
        if term_match:
            slots["term_months"] = int(term_match.group(1))
        elif year_match:
            slots["term_months"] = int(year_match.group(1)) * 12
    rate_match = re.search(r"(?:lãi|lai|rate)\s*(\d+(?:[.,]\d+)?)\s*%?", lower)
    if rate_match and ("loan" in intent or "installment" in intent):
        slots["annual_rate"] = Decimal(rate_match.group(1).replace(",", "."))

    # 2. Finance Category / Note heuristics
    if any(w in lower for w in ["trà sữa", "cà phê", "cafe", "ăn trưa", "ăn sáng", "ăn tối", "cơm", "phở", "bún", "bánh mì"]):
        slots["category"] = "Ăn uống"
        slots["note"] = finance_note
    elif any(w in lower for w in ["xăng", "grab", "be", "taxi", "gửi xe", "xe bus"]):
        slots["category"] = "Di chuyển"
        slots["note"] = finance_note
    elif any(w in lower for w in ["tiền điện", "tiền nước", "tiền mạng", "internet", "tiền nhà", "tiền trọ"]):
        slots["category"] = "Hóa đơn"
        slots["note"] = finance_note
    elif any(w in lower for w in ["shopee", "tiki", "lazada", "mua sắm", "quần áo"]):
        slots["category"] = "Mua sắm"
        slots["note"] = finance_note
    elif any(w in lower for w in ["thuốc", "bệnh viện", "khám bệnh", "sức khỏe"]):
        slots["category"] = "Sức khỏe"
        slots["note"] = finance_note
    elif any(w in lower for w in ["học phí", "tiếng anh", "khóa học", "sách giáo khoa"]):
        slots["category"] = "Giáo dục"
        slots["note"] = finance_note

    if "add_expense" in intent and slots.get("amount") is not None and not slots.get("category") and not slots.get("note"):
        slots["note"] = finance_note

    # 3. Source heuristic for income
    if "income" in intent:
        if "lương" in lower:
            slots["source"] = "Lương"
        elif "thưởng" in lower:
            slots["source"] = "Tiền thưởng"
        elif "bán hàng" in lower:
            slots["source"] = "Bán hàng"
        elif "cho thuê" in lower:
            slots["source"] = "Cho thuê"
        elif "bán đồ cũ" in lower:
            slots["source"] = "Bán đồ cũ"
        elif "mẹ cho" in lower or "bố cho" in lower or "ba cho" in lower:
            slots["source"] = "Gia đình chu cấp"

    # 4. Debt Query heuristic
    if "query_debt" in intent:
        if any(w in lower for w in ["ai nợ", "ai vay", "ai mượn", "ai thiếu", "người ta nợ", "con nợ", "cho vay", "cho mượn"]):
            slots["debt_type"] = "lend"
        elif any(w in lower for w in ["tôi nợ", "tôi vay", "tôi mượn", "tôi thiếu", "mình nợ", "tao nợ"]):
            slots["debt_type"] = "borrow"
        else:
            slots["debt_type"] = "all"

        for name in ["tuấn", "hải", "lan", "nam", "huy", "hùng", "thảo", "hoàng", "hương", "minh", "linh", "mẹ"]:
            if name in lower:
                slots["person"] = name.capitalize()
                break

    if any(key in intent for key in ("record_debt", "debt_repay")):
        if any(phrase in lower for phrase in ("gửi lại", "trả lại cho tôi", "trả nợ cho tôi", "thu nợ", "vừa trả")):
            slots["debt_type"] = "lend"
        elif any(phrase in lower for phrase in ("tôi trả", "mình trả", "tôi thanh toán", "tôi trả nợ")):
            slots["debt_type"] = "borrow"
        elif "record_debt" in intent:
            if re.search(r"\bcho\s+.+?\s+(?:vay|mượn)\b", lower):
                slots["debt_type"] = "lend"
            elif any(phrase in lower for phrase in ("tôi vay", "mình vay", "mượn thằng", "mượn anh", "mượn chị", "mượn bác")):
                slots["debt_type"] = "borrow"
            else:
                slots.setdefault("debt_type", "lend")
        for name in ["tuấn", "hải", "lan", "nam", "huy", "hùng", "hằng", "phương", "thảo", "hoàng", "hương", "minh", "linh", "mẹ", "bố"]:
            if name in lower:
                slots.setdefault("person", name.capitalize())
                break
        if not slots.get("person") and "record_debt" in intent:
            person_match = re.search(
                r"\bcho\s+(.+?)\s+(?:vay|mượn)\b",
                text,
                re.IGNORECASE,
            )
            if person_match:
                slots["person"] = person_match.group(1).strip(" .?!")

    if "transfer" in intent:
        account_match = re.search(r"(?:từ|tu)\s+(.+?)\s+(?:sang|qua|vào|vao)\s+(.+?)(?:\s+(?:giúp|giup|nhé|nhe|đi|di)\b|$)", lower)
        if not account_match:
            account_match = re.search(r"(?:vào|vao)\s+(.+?)\s+(?:từ|tu)\s+(.+?)(?:\s+(?:giúp|giup|nhé|nhe|đi|di)\b|$)", lower)
        if account_match:
            if "vào" in account_match.group(0) or "vao" in account_match.group(0):
                slots["to_account"] = account_match.group(1).strip()
                slots["from_account"] = account_match.group(2).strip()
            else:
                slots["from_account"] = account_match.group(1).strip()
                slots["to_account"] = account_match.group(2).strip()

    if "split_bill" in intent:
        people_match = re.search(r"(?:cho|với|voi)\s+(\d+)\s*(?:người|nguoi|đứa|dua)", lower)
        if people_match:
            slots["participants"] = int(people_match.group(1))

    if "query_transactions" in intent:
        known_category = next((value for value in ("ăn uống", "đi lại", "di chuyển", "mua sắm", "hóa đơn", "giáo dục") if value in lower), None)
        if known_category:
            slots["category"] = known_category
        time_range = (
            "yesterday" if "hôm qua" in lower or "hom qua" in lower
            else "today" if "hôm nay" in lower or "hom nay" in lower
            else "week" if "tuần này" in lower or "tuan nay" in lower
            else "all"
        )
        slots.setdefault("time_range", time_range)
    elif "query_category_total" in intent:
        known_category = next(
            (value for value in ("ăn uống", "di chuyển", "mua sắm", "hóa đơn", "giáo dục", "sức khỏe", "giải trí") if value in lower),
            None,
        )
        if known_category:
            slots["category"] = known_category
    if "transaction" in intent and any(
        phrase in lower for phrase in ("vừa ghi", "khoản vừa ghi", "giao dịch này", "khoản này", "giao dịch gần nhất")
    ):
        slots["latest_transaction"] = True
    if "categorize_transaction" in intent:
        category_match = re.search(
            r"(?:vào|thành|sang(?:\s+nhóm)?|danh mục)\s+(.+?)\s*$",
            text,
            re.IGNORECASE,
        )
        if category_match:
            category_value = category_match.group(1).strip(" .?!").casefold()
            slots["new_category"] = {
                "tiền ăn": "Ăn uống",
                "ăn uống": "Ăn uống",
                "đồ ăn": "Ăn uống",
                "di chuyển": "Di chuyển",
                "mua sắm": "Mua sắm",
                "hóa đơn": "Hóa đơn",
                "sức khỏe": "Sức khỏe",
                "giáo dục": "Giáo dục",
            }.get(category_value, category_match.group(1).strip(" .?!"))
    elif "query_by_tag" in intent:
        tag = re.search(
            r"(?:tag|nhãn|nhan|môn|mon|dự án|du an)\s+(.+?)(?:\s+(?:nào|nao|đi|di|nhé|nhe)|$)",
            text,
            re.IGNORECASE,
        )
        if tag:
            slots["keyword"] = tag.group(1).strip(" .?!")
    elif "search" in intent:
        keyword = re.search(
            r"(?:có chữ|chứa|từ khóa|từ khoá|tìm việc|tìm task)\s+(.+?)(?:\s+(?:không|đi|nhé)|$)",
            text,
            re.IGNORECASE,
        )
        if not keyword:
            keyword = re.search(r"(?:ghi việc|ghi task|việc)\s+(.+?)(?:\s+không|$)", text, re.IGNORECASE)
        slots["keyword"] = keyword.group(1).strip(" .?!") if keyword else text

    if "budget" in intent:
        slots.setdefault("category", "all")
    if "bill_due_reminder" in intent:
        bill_name = re.sub(
            r"^(?:tạo lịch nhắc|tạo nhắc|nhắc hạn|nhắc tôi|nhắc)\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )
        bill_name = re.sub(r"\b\d{3,}\b", " ", bill_name)
        bill_name = re.sub(
            r"\s+(?:vào\s+)?(?:ngày mai|mai|hôm nay|cuối tháng|trước ngày\s+\d{1,2}|ngày\s+\d{1,2}).*$",
            "",
            bill_name,
            flags=re.IGNORECASE,
        ).strip(" .?!")
        if bill_name:
            slots["bill_name"] = bill_name
        due_date = resolve_relative_deadline(text, current_date)
        if due_date:
            slots["due_date"] = due_date.isoformat()

    # 5. Task title extraction
    if intent.startswith("task."):
        text = re.sub(
            r"^(?:onis(?:\s+ơi)?|trợ lý(?:\s+ơi)?)\s*[,!:]?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"^(?:ghi giùm|nhắc nè|note lại|làm ơn|giúp tôi|bạn giúp mình)\s*[:,]?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )
        lower = text.lower()
        title = re.sub(
            r"^(?:tạo(?:\s+(?:task|việc|deadline|nhắc nhở))?|thêm(?:\s+(?:việc|task|thói quen|lịch(?: hẹn)?))?|nhắc tôi|đặt lịch(?: hẹn)?|lên lịch|cần làm|hoàn thành|xóa task|delete task|hủy|huỷ|đổi hạn|đổi lịch|dời lịch|lùi lịch|dời|lùi|hoãn|tìm|tìm kiếm)\s*",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()
        title = re.sub(
            r"\s+(?:lại sang|lúc|vào|sang|thành)\s+(?:(?:\d{1,2}(?::\d{2})?\s*(?:h|giờ))|(?:thứ\s*[2-7]|chủ nhật)).*$",
            "",
            title,
            flags=re.IGNORECASE,
        ).strip()
        title = re.sub(r"\s+(?:nha|nhé|nhe|giùm|giup minh)$", "", title, flags=re.IGNORECASE).strip()
        title = re.sub(
            r"\s+(?:trước|vào|lúc|ngày|hạn)\s+(?:(?:\d{1,2}(?::\d{2})?\s*(?:h|giờ))\s+)?"
            r"(?:hôm nay|ngày mai|mai|ngày mốt|ngày kia|mốt|tuần sau|tuần tới)\s*$",
            "",
            title,
            flags=re.IGNORECASE,
        ).strip()
        if title:
            slots["title"] = title
        assignment = re.search(
            r"phân việc\s+(.+?)\s+cho\s+([^\s,.!?]+)",
            text,
            flags=re.IGNORECASE,
        )
        if intent == "task.assign" and assignment:
            slots["title"] = assignment.group(1).strip(" .?!")
            slots["task_query"] = slots["title"]
            slots["assignee"] = assignment.group(2).strip()
            slots["create_task"] = True
        deadline = resolve_relative_deadline(text, current_date)
        if deadline:
            slots["deadline"] = deadline.isoformat()

    if intent in {"task.schedule_event", "task.update_event", "task.detect_schedule_conflict"} and slots.get("deadline"):
        slots.setdefault("start_time", slots["deadline"])
    if intent == "task.reschedule" and slots.get("deadline"):
        slots["new_deadline"] = slots["deadline"]
    if intent == "task.create_recurring":
        slots.setdefault("recurrence", "theo lịch người dùng nói")
    if intent == "task.plan_schedule":
        slots.setdefault("time_frame", "hôm nay" if "hôm nay" in lower or "hom nay" in lower else "tuần này")
    if intent == "finance.savings_goal":
        slots.setdefault("goal_name", text)
    if intent == "cross.plan_expense_task":
        plan_name = re.search(
            r"(?:lập kế hoạch|lập plan|plan|kế hoạch)\s+(?:tổ chức\s+)?(.+?)(?:\s+(?:ngân sách|kinh phí|dự chi|chi phí|budget)\b|$)",
            text,
            re.IGNORECASE,
        )
        if plan_name:
            slots["event_name"] = plan_name.group(1).strip(" .?!")
        else:
            activity = re.search(
                r"(?:đi|tổ chức|chuyển)\s+(.+?)(?:\s+(?:ngân sách|kinh phí|dự chi|chi phí|budget)\b|$)",
                text,
                re.IGNORECASE,
            )
            if activity:
                slots["event_name"] = activity.group(1).strip(" .?!")

    record_id = re.search(
        r"\b(?:mã|id)\s*(?:giao dịch|công việc|mục tiêu|ngân sách|lời nhắc)?\s*[:#]?\s*([a-z0-9_-]{4,})\b",
        lower,
    )
    if record_id:
        slots["record_id"] = record_id.group(1)
        if intent.startswith("finance.") and "transaction" in intent:
            slots["transaction_id"] = record_id.group(1)
        if intent.startswith("task."):
            slots["task_id"] = record_id.group(1)

    if intent in {"finance.update_transaction", "finance.delete_transaction", "finance.categorize_transaction"}:
        if any(cue in lower for cue in ("gần nhất", "vừa rồi", "vừa ghi", "mới ghi")):
            slots["latest_transaction"] = True
        query = re.search(
            r"(?:giao dịch|khoản chi|khoản thu|khoản)\s+(.+?)(?:\s+(?:thành|sang nhóm|vừa rồi|gần nhất|mới nhất)|$)",
            lower,
        )
        if query:
            slots["transaction_query"] = query.group(1).strip(" .?!")
        category_match = re.search(
            r"(?:sang nhóm|thành danh mục|danh mục)\s+(.+?)(?:\s+(?:giúp|nhé|đi)|$)",
            text,
            flags=re.IGNORECASE,
        )
        if category_match:
            slots["new_category"] = category_match.group(1).strip(" .?!")
        elif "ăn uống" in lower:
            slots["new_category"] = "Ăn uống"

    if intent.startswith("finance.") and any(
        key in intent for key in ("budget", "saving_goal", "savings", "saving_contribution", "withdraw_savings")
    ):
        category = next(
            (item for item in ("ăn uống", "mua sắm", "sinh hoạt", "nhà ở", "đi lại", "di chuyển", "giáo dục", "giải trí", "học tập")
             if item in lower),
            None,
        )
        if category:
            slots["category"] = category.title()
        threshold = re.search(r"(\d{1,3})\s*(?:phần trăm|%)", lower)
        if threshold and intent == "finance.set_budget_alert":
            slots["threshold_percent"] = int(threshold.group(1))
        if "saving" in intent or "savings" in intent:
            name = re.search(r"(?:quỹ|mục tiêu)\s+(.+?)(?:\s+(?:là|đã đạt|thành|với|số tiền)|$)", text, re.IGNORECASE)
            if name:
                goal_name = re.sub(r"^\s*tiết kiệm\s+", "", name.group(1), flags=re.IGNORECASE)
                goal_name = re.sub(r"\s+\d{4,}\s*$", "", goal_name)
                slots["goal_name"] = goal_name.strip(" .?!")

    if intent == "finance.calculate_saving_interest":
        rate = re.search(r"(?:lãi suất|lãi|rate)\s*(\d+(?:[.,]\d+)?)", lower)
        term_years = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:năm|nam|year)", lower)
        term_months = re.search(r"(\d+)\s*tháng", lower)
        if rate:
            slots["annual_rate"] = Decimal(rate.group(1).replace(",", "."))
        if term_years:
            slots["years"] = Decimal(term_years.group(1).replace(",", "."))
        elif term_months:
            slots["years"] = Decimal(term_months.group(1)) / Decimal(12)
        else:
            # A request without an explicit term must be clarified, not guessed.
            slots.pop("years", None)
        if slots.get("amount") is not None:
            slots["principal"] = slots["amount"]

    if intent.startswith("task."):
        task_ref = re.search(
            r"(?:task|công việc|việc)\s+(?:tên\s+)?(.+?)(?:\s+(?:sang|thành|cho|vào|lúc|ngày|trước)|$)",
            text,
            re.IGNORECASE,
        )
        if task_ref:
            slots["task_query"] = task_ref.group(1).strip(" .?!")
        if any(cue in lower for cue in ("cao", "khẩn cấp", "ưu tiên cao")):
            slots["priority"] = "high"
        elif "thấp" in lower:
            slots["priority"] = "low"
        assignee = re.search(r"(?:giao|phân việc|phân công).+?\s+cho\s+([^\s,.!?]+)", text, re.IGNORECASE)
        if assignee:
            slots["assignee"] = assignee.group(1).strip()
        duration = re.search(
            r"(\d+(?:[.,]\d+)?|một|mot|hai|ba|bốn|bon|năm|nam|sáu|sau|bảy|bay|tám|tam|chín|chin)\s*(tiếng|giờ|phút)",
            lower,
        )
        if duration and intent == "task.record_work_session":
            spoken_numbers = {
                "một": 1, "mot": 1, "hai": 2, "ba": 3, "bốn": 4, "bon": 4,
                "năm": 5, "nam": 5, "sáu": 6, "sau": 6, "bảy": 7, "bay": 7,
                "tám": 8, "tam": 8, "chín": 9, "chin": 9,
            }
            number = duration.group(1)
            minutes = Decimal(str(spoken_numbers.get(number, number)).replace(",", "."))
            slots["duration_minutes"] = int(minutes * (60 if duration.group(2) in {"tiếng", "giờ"} else 1))
        step = re.search(r"(?:thêm bước|bước con)\s+(.+?)\s+(?:vào|cho)\s+(?:task|công việc)", text, re.IGNORECASE)
        if step:
            slots["subtask_title"] = step.group(1).strip(" .?!")
        reminder_name = re.search(r"(?:nhắc nhở|lời nhắc)\s+(.+?)(?:\s+(?:đi|lại|sau|nhé|nữa)|$)", text, re.IGNORECASE)
        if reminder_name:
            slots["reminder_name"] = reminder_name.group(1).strip(" .?!")
        if intent == "task.snooze_reminder":
            snooze = re.search(r"(\d+)\s*(phút|giờ)", lower)
            if snooze:
                slots["snooze_minutes"] = int(snooze.group(1)) * (60 if snooze.group(2) == "giờ" else 1)

    if intent.startswith("system."):
        memory = re.search(r"(?:nhớ rằng|ghi nhớ|nhớ|lưu thông tin)\s+(.+)", text, re.IGNORECASE)
        if memory:
            slots["memory"] = memory.group(1).strip(" .?!")
        elif intent in {"system.forget_information", "system.recall_information"}:
            slots["memory"] = re.sub(
                r"^(?:quên|xóa|xoa|hãy quên|tôi từng nói|mình từng nói|tôi đã nói)\s*",
                "",
                text,
                flags=re.IGNORECASE,
            ).strip(" .?!")

    return slots


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    database_connected: bool
    model_loaded: bool
    supported_intents_count: int
    intents: list[str]


class ClassifyRequest(BaseModel):
    text: str = Field(..., min_length=1, description="User utterance to classify")


class ClassifyResponse(BaseModel):
    intent: str
    confidence: float
    route: str  # FAST_PATH, REASONING_PATH, or RAG_AGENT_PATH
    latency_ms: float
    raw_slots: dict[str, Any] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    session_id: str = Field(default="default_session", description="Unique conversation session ID")
    user_id: str = Field(default="default_user", description="Unique user identifier")
    text: str = Field(..., min_length=1, description="Message text from user")
    slots: dict[str, Any] | None = Field(default=None, description="Explicit slot overrides if any")
    user_confirmed: bool = Field(default=False, description="Explicit approval for sensitive actions")
    idempotency_key: str | None = Field(default=None, description="Stable key used to prevent duplicate HITL execution")
    response_mode: Literal["text", "voice"] = Field(
        default="text",
        description="Use a concise narration prompt for voice replies.",
    )


class AuthCredentials(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=256)


class RegisterRequest(AuthCredentials):
    name: str = Field(..., min_length=1, max_length=100)


class AuthResponse(BaseModel):
    user: dict[str, Any]
    access_token: str
    token_type: str = "Bearer"


class TransactionRequest(BaseModel):
    amount: Decimal = Field(..., gt=0)
    type: str = Field(..., pattern="^(income|expense|transfer)$")
    description: str = Field(..., min_length=1, max_length=500)
    category: str = "Khác"
    account: str = "default_account"


class TransactionUpdateRequest(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0)
    type: str | None = Field(default=None, pattern="^(income|expense|transfer)$")
    description: str | None = Field(default=None, min_length=1, max_length=500)
    category: str | None = None
    account: str | None = None


class TaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = None
    deadline: str | None = None
    priority: str = "medium"
    category: str = "Chung"
    is_important: bool = False
    is_event: bool = False
    start_time: str | None = None
    location: str | None = None
    recurrence: str | None = None
    parent_id: str | None = None
    assignee: str | None = None


class RecordRequest(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)


class CorrectionRequest(BaseModel):
    transaction_id: str
    raw_description: str
    ai_predicted_category: str
    user_corrected_category: str


class HitlApprovalRequest(BaseModel):
    idempotency_key: str = Field(..., min_length=1, max_length=200)
    user_id: str = "default_user"
    action: str = Field(
        ...,
        pattern="^(task_delete|savings_create|loan_apply|transfer|transaction_delete|budget_delete|savings_delete|event_delete|reminder_delete|debt_delete|debt_repayment_delete|plan_delete|work_session_delete|savings_contribution_delete|budget_alert_delete)$",
    )
    payload: dict[str, Any] = Field(default_factory=dict)


def _resolve_user(authorization: str | None) -> dict[str, Any] | None:
    if not authorization:
        if AUTH_REQUIRED:
            raise HTTPException(status_code=401, detail="Cần đăng nhập để sử dụng API này.")
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.casefold() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Authorization phải có dạng Bearer token.")
    try:
        user_id = verify_access_token(
            token,
            os.getenv("AUTH_SECRET", ""),
            os.getenv("AUTH_JWT_ISSUER", "onisagent").strip(),
        )
        with postgres.SessionLocal() as db:
            user = db.scalar(select(AuthUser).where(AuthUser.id == user_id))
        if not user or not user.is_active:
            raise ValueError("Tài khoản không tồn tại.")
        return {
            "id": str(user.id),
            "email": user.email,
            "name": user.display_name,
        }
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Token không hợp lệ hoặc đã hết hạn.") from exc



@app.get("/api/v1/transactions", tags=["Transactions"])
def list_transactions(
    category: str | None = None,
    keyword: str | None = None,
    authorization: str | None = Header(default=None),
):
    user = _resolve_user(authorization)
    if not user and AUTH_REQUIRED:
        raise HTTPException(status_code=401, detail="Cần đăng nhập.")
    user_id = user["id"] if user else "default_user"
    return {
        "transactions": storage.list_transactions(
            user_id,
            category=category,
            keyword=keyword,
        )
    }


@app.post("/api/v1/transactions", status_code=status.HTTP_201_CREATED, tags=["Transactions"])
def create_transaction(request: TransactionRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    if not user and AUTH_REQUIRED:
        raise HTTPException(status_code=401, detail="Cần đăng nhập.")
    user_id = user["id"] if user else "default_user"
    item = storage.add_transaction(
        user_id,
        amount=request.amount,
        transaction_type=request.type,
        description=request.description,
        category=request.category,
        account=request.account,
    )
    return {"transaction": item}


@app.get("/api/v1/transactions/{transaction_id}", tags=["Transactions"])
def get_transaction(transaction_id: str, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = storage.get_transaction(user_id, transaction_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch.")
    return {"transaction": item}


@app.patch("/api/v1/transactions/{transaction_id}", tags=["Transactions"])
def update_transaction(transaction_id: str, request: TransactionUpdateRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = storage.update_transaction(user_id, transaction_id, request.model_dump(exclude_none=True))
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch.")
    return {"transaction": item}


@app.delete("/api/v1/transactions/{transaction_id}", tags=["Transactions"])
def delete_transaction(transaction_id: str, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = storage.delete_transaction(user_id, transaction_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch.")
    return {"ok": True, "transaction": item}


@app.get("/api/v1/tasks", tags=["Tasks"])
def list_tasks(status_filter: str | None = None, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    return {"tasks": storage.list_tasks(user_id, status=status_filter or "all")}


@app.post("/api/v1/tasks", status_code=status.HTTP_201_CREATED, tags=["Tasks"])
def create_task(request: TaskRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = storage.add_task(user_id, request.model_dump(exclude_none=True))
    return {"task": item}


@app.patch("/api/v1/tasks/{task_id}", tags=["Tasks"])
def update_task(task_id: str, request: dict[str, Any], authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    new_status = str(request["status"]) if request.get("status") is not None else None
    item = storage.update_task(user_id, {"task_id": task_id, **request}, new_status)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy công việc.")
    return {"task": item}


@app.delete("/api/v1/tasks/{task_id}", tags=["Tasks"])
def delete_task_api(task_id: str, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = next(
        (
            task for task in storage.list_tasks(user_id, status="all")
            if task.get("id") == task_id
        ),
        None,
    )
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy công việc.")
    return {
        "ok": False,
        "status": "BLOCKED",
        "requires_hitl": True,
        "task": item,
        "message": "Cần xác nhận HITL trước khi xóa công việc.",
    }


@app.get("/api/v1/savings-goals", tags=["Savings"])
def list_savings_goals(authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    return {"savings_goals": storage.list_records("savings_goals", user_id)}


@app.post("/api/v1/savings-goals", status_code=status.HTTP_201_CREATED, tags=["Savings"])
def create_savings_goal(request: RecordRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = storage.add_record("savings_goals", user_id, request.values)
    return {"savings_goal": item}


@app.post("/api/v1/savings-goals/{goal_id}/contributions", status_code=status.HTTP_201_CREATED, tags=["Savings"])
def create_savings_contribution(
    goal_id: str, request: RecordRequest, authorization: str | None = Header(default=None)
):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    try:
        amount = Decimal(str(request.values.get("amount", "0")))
        result = storage.record_savings_contribution(user_id, goal_id, amount)
    except (ValueError, InvalidOperation) as exc:
        raise HTTPException(status_code=422, detail="Số tiền đóng góp không hợp lệ.") from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục tiêu tiết kiệm.")
    if result.get("error"):
        raise HTTPException(status_code=409, detail="Số dư mục tiêu không đủ để rút.")
    return result


@app.get("/api/v1/debts", tags=["Debts"])
def list_debts(authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    return {"debts": storage.list_records("debts", user_id)}


@app.post("/api/v1/debts", status_code=status.HTTP_201_CREATED, tags=["Debts"])
def create_debt(request: RecordRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    item = storage.add_record("debts", user_id, request.values)
    return {"debt": item}


@app.post("/api/v1/debts/{debt_id}/repayments", status_code=status.HTTP_201_CREATED, tags=["Debts"])
def create_debt_repayment(
    debt_id: str, request: RecordRequest, authorization: str | None = Header(default=None)
):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    debt = storage.get_record("debts", user_id, debt_id)
    if debt is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khoản nợ.")
    try:
        amount = Decimal(str(request.values.get("amount", "0")))
    except (ValueError, InvalidOperation) as exc:
        raise HTTPException(status_code=422, detail="Số tiền trả không hợp lệ.") from exc
    if not amount.is_finite() or amount <= 0:
        raise HTTPException(status_code=422, detail="Số tiền trả phải lớn hơn 0.")
    result = storage.repay_debt(
        user_id, str(debt.get("person", "")), str(debt.get("debt_type", "")), amount,
        debt_id=debt_id,
    )
    if result is None:
        raise HTTPException(status_code=409, detail="Khoản nợ đã đóng hoặc không thể ghi nhận trả nợ.")
    if result.get("error"):
        raise HTTPException(status_code=409, detail="Số tiền trả vượt dư nợ còn lại.")
    return result


DOMAIN_RECORD_COLLECTIONS = {
    "budgets",
    "debts",
    "debt_repayments",
    "savings_goals",
    "reminders",
    "plans",
    "work_sessions",
    "savings_contributions",
    "budget_alerts",
    "user_memories",
}


@app.get("/api/v1/records/{collection}", tags=["Domain records"])
def list_domain_records(collection: str, authorization: str | None = Header(default=None)):
    if collection not in DOMAIN_RECORD_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm dữ liệu.")
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    return {"records": storage.list_records(collection, user_id)}


@app.post("/api/v1/records/{collection}", status_code=status.HTTP_201_CREATED, tags=["Domain records"])
def create_domain_record(
    collection: str,
    request: RecordRequest,
    authorization: str | None = Header(default=None),
):
    if collection not in DOMAIN_RECORD_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm dữ liệu.")
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    return {"record": storage.add_record(collection, user_id, request.values)}


@app.patch("/api/v1/records/{collection}/{record_id}", tags=["Domain records"])
def update_domain_record(
    collection: str,
    record_id: str,
    request: RecordRequest,
    authorization: str | None = Header(default=None),
):
    if collection not in DOMAIN_RECORD_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm dữ liệu.")
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    record = storage.update_record(collection, user_id, record_id, request.values)
    if record is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu.")
    return {"record": record}


@app.delete("/api/v1/records/{collection}/{record_id}", tags=["Domain records"])
def delete_domain_record(
    collection: str,
    record_id: str,
    authorization: str | None = Header(default=None),
):
    if collection not in DOMAIN_RECORD_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm dữ liệu.")
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    try:
        record = storage.delete_record(collection, user_id, record_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu.")
    return {"record": record}


@app.post("/api/v1/transactions/corrections", status_code=status.HTTP_201_CREATED, tags=["Corrections"])
def add_transaction_correction(request: CorrectionRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else "default_user"
    transaction = storage.get_transaction(user_id, request.transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch.")
    item = storage.add_correction(user_id, request.model_dump())
    storage.update_transaction(
        user_id,
        request.transaction_id,
        {"category": request.user_corrected_category},
    )
    return {"correction": item}


@app.post("/api/v1/hitl/approve", tags=["HITL"])
def approve_hitl(request: HitlApprovalRequest, authorization: str | None = Header(default=None)):
    user = _resolve_user(authorization)
    user_id = user["id"] if user else request.user_id
    existing = storage.get_approval(user_id, request.idempotency_key)
    if existing is not None:
        return {"ok": True, "approval": existing}
    payload = request.payload
    if request.action == "transfer":
        try:
            amount = Decimal(str(payload.get("amount")))
        except (InvalidOperation, TypeError, ValueError):
            raise HTTPException(status_code=422, detail="Số tiền chuyển không hợp lệ.")
        from_account = payload.get("from_account")
        to_account = payload.get("to_account")
        if (
            not amount.is_finite()
            or amount <= 0
            or not isinstance(from_account, str)
            or not from_account.strip()
            or not isinstance(to_account, str)
            or not to_account.strip()
        ):
            raise HTTPException(status_code=422, detail="Thông tin chuyển khoản không hợp lệ.")
        payload["from_account"] = from_account.strip()
        payload["to_account"] = to_account.strip()
    elif request.action == "task_delete":
        tasks = storage.list_tasks(user_id, status="all")
        matches = [
            task for task in tasks
            if (payload.get("task_id") and task["id"] == payload["task_id"])
            or (
                payload.get("title")
                and str(payload["title"]).casefold() in task["title"].casefold()
            )
        ]
        if not matches:
            raise HTTPException(status_code=404, detail="Không tìm thấy công việc cần xóa.")
    elif request.action == "event_delete":
        if not any(
            task["id"] == payload.get("task_id") and task.get("is_event") is True
            for task in storage.list_tasks(user_id, status="all")
        ):
            raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện cần xóa.")
    elif request.action == "transaction_delete":
        if not storage.get_transaction(user_id, str(payload.get("transaction_id", ""))):
            raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch cần xóa.")
    elif request.action == "debt_repayment_delete":
        repayment = storage.get_record(
            "debt_repayments", user_id, str(payload.get("record_id", ""))
        )
        if not repayment:
            raise HTTPException(status_code=404, detail="Không tìm thấy lần trả nợ cần xóa.")
        if not storage.get_record("debts", user_id, str(repayment.get("debt_id", ""))):
            raise HTTPException(status_code=409, detail="Khoản nợ gốc không còn tồn tại.")
    elif request.action in {
        "budget_delete",
        "savings_delete",
        "reminder_delete",
        "debt_delete",
        "plan_delete",
        "work_session_delete",
        "savings_contribution_delete",
        "budget_alert_delete",
    }:
        collection = {
            "budget_delete": "budgets",
            "savings_delete": "savings_goals",
            "reminder_delete": "reminders",
            "debt_delete": "debts",
            "plan_delete": "plans",
            "work_session_delete": "work_sessions",
            "savings_contribution_delete": "savings_contributions",
            "budget_alert_delete": "budget_alerts",
        }[request.action]
        if not storage.get_record(collection, user_id, str(payload.get("record_id", ""))):
            raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu cần xóa.")
    elif request.action == "savings_create":
        try:
            target = Decimal(str(payload.get("target_amount")))
        except (InvalidOperation, TypeError, ValueError):
            raise HTTPException(status_code=422, detail="Số tiền mục tiêu không hợp lệ.")
        if not target.is_finite() or target <= 0 or not (payload.get("goal_name") or payload.get("title")):
            raise HTTPException(status_code=422, detail="Tên và số tiền mục tiêu tiết kiệm là bắt buộc.")
    elif request.action == "loan_apply":
        try:
            principal = Decimal(str(payload.get("principal")))
            months = int(payload.get("term_months"))
            rate = Decimal(str(payload.get("annual_rate")))
        except (InvalidOperation, TypeError, ValueError):
            raise HTTPException(status_code=422, detail="Thông tin kế hoạch vay không hợp lệ.")
        if not principal.is_finite() or principal <= 0 or months <= 0 or not rate.is_finite() or rate < 0:
            raise HTTPException(status_code=422, detail="Thông tin kế hoạch vay không hợp lệ.")
    try:
        approval = storage.approve_and_execute(
            user_id, request.idempotency_key, request.action, payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return {"ok": True, "approval": approval}


class ChatResponse(BaseModel):
    session_id: str
    intent: str
    confidence: float
    route: str
    status: str  # "READY", "NEED_CLARIFICATION", "BLOCKED", "FAILED"
    message: str
    reply: str  # Backwards compatibility alias
    quick_replies: list[str] = Field(default_factory=list)
    slots: dict[str, Any] = Field(default_factory=dict)
    data: dict[str, Any] | None = None
    requires_hitl: bool = False
    latency_ms: float


def _record_chat_response(
    response: ChatResponse,
    session_id: str,
    user_id: str,
) -> ChatResponse:
    try:
        state.session_manager.append_message(
            session_id=session_id,
            user_id=user_id,
            role="assistant",
            content=response.reply,
        )
    except RedisError:
        logger.exception("Could not persist assistant context in Redis.")
        response.data = {
            **(response.data or {}),
            "session_context_warning": "Chat history could not be saved to Redis.",
        }
    return response


def _run_rag_agent(
    request: ChatRequest,
    user_id: str,
    intent: str,
    confidence: float,
    slots: dict[str, Any],
    history: list[dict[str, str]],
    started_at: float,
) -> ChatResponse:
    retrieved = get_intent_retriever().retrieve(request.text)
    context = {
        "predicted_intent": intent,
        "kev_confidence": round(confidence, 4),
        "parsed_slots": slots,
        "retrieved_examples": retrieved,
    }
    try:
        result = ollama_client.generate_agent_response(
            prompt=request.text,
            system_prompt=RAG_AGENT_PROMPT,
            context=context,
            tools=TOOL_DEFINITIONS,
            tool_executor=lambda name, arguments: execute_database_tool(
                name,
                arguments,
                user_id,
                storage,
            ),
            history=history,
        )
    except httpx.HTTPError as exc:
        logger.exception("RAG agent could not reach Ollama.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Trợ lý AI hiện chưa kết nối được mô hình ngôn ngữ.",
        ) from exc
    except RuntimeError as exc:
        logger.exception("RAG agent returned an invalid response.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Mô hình ngôn ngữ trả về phản hồi không hợp lệ.",
        ) from exc

    confirmation = result.get("confirmation")
    response_data: dict[str, Any] = {
        "provider": "ollama",
        "model": ollama_client.model,
        "retrieved_sources": [
            {
                "source": item.get("source"),
                "intent": item.get("intent"),
                "score": item.get("score"),
            }
            for item in retrieved
        ],
        "tools_used": [item["tool"] for item in result.get("tool_results", [])],
    }
    response_status = "READY"
    requires_hitl = False
    if confirmation:
        action = confirmation.get("action")
        payload = confirmation.get("payload")
        allowed_actions = {
            "task_delete",
            "savings_create",
            "loan_apply",
            "transfer",
            "transaction_delete",
            "budget_delete",
            "savings_delete",
            "event_delete",
            "reminder_delete",
            "debt_delete",
            "debt_repayment_delete",
            "plan_delete",
            "work_session_delete",
            "savings_contribution_delete",
            "budget_alert_delete",
        }
        if not isinstance(action, str) or action not in allowed_actions or not isinstance(payload, dict):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Yêu cầu xác nhận từ mô hình không hợp lệ.",
            )
        response_status = "BLOCKED"
        requires_hitl = True
        response_data.update(
            {
                "requires_confirmation": True,
                "hitl_action": action,
                "hitl_payload": payload,
                "idempotency_key": request.idempotency_key or uuid4().hex,
            }
        )

    reply = str(result["reply"])
    return _record_chat_response(
        ChatResponse(
            session_id=request.session_id,
            intent=intent,
            confidence=round(confidence, 4),
            route="RAG_AGENT_PATH",
            status=response_status,
            message=reply,
            reply=reply,
            quick_replies=["Xem dữ liệu đã lưu", "Hỏi lại"],
            slots=slots,
            data=response_data,
            requires_hitl=requires_hitl,
            latency_ms=round((time.perf_counter() - started_at) * 1000, 2),
        ),
        request.session_id,
        user_id,
    )


# ----------------- DETERMINISTIC ACTION EXECUTOR -----------------
def execute_fast_path_action(intent: str, slots: dict[str, Any], user_id: str = "default_user") -> tuple[str, dict[str, Any] | None, list[str]]:
    """Execute zero-LLM deterministic action using pure Decimal calculator or response templates.

    Returns:
        (reply_message, result_data, quick_replies)
    """
    clean_slots = {
        k: float(v) if isinstance(v, Decimal) else v
        for k, v in slots.items()
    }

    if intent in EXPANDED_READ_ONLY_INTENTS:
        return execute_expanded_intent(intent, clean_slots, user_id, storage)
    if intent in NEW_100_INTENTS:
        return execute_intent_100(intent, clean_slots, user_id, storage)

    # 1. Task Domain Templates
    if intent in {"task.query_today", "task.query"}:
        tasks = storage.list_tasks(user_id, status="pending")
        task_names = "; ".join(task.get("title", "Công việc") for task in tasks[:5]) or "không có việc đang chờ"
        return (
            f"📅 **Danh sách công việc hôm nay của bạn:** {len(tasks)} việc đang chờ: {task_names}.",
            {"count": len(tasks), "tasks": tasks},
            ["Thêm việc mới", "Xem deadline tuần"],
        )

    if intent == "task.query_deadline":
        tasks = storage.list_tasks(user_id, status="pending")
        now = datetime.now(timezone.utc)
        deadlines = [
            task for task in tasks
            if (due := _task_due_datetime(task)) is not None
            and now <= due <= now + timedelta(hours=48)
        ]
        deadline_names = "; ".join(
            f"{task.get('title', 'Công việc')} ({task.get('deadline') or task.get('due_date')})"
            for task in deadlines[:5]
        ) or "không có việc đến hạn trong khoảng này"
        return (
            f"⏰ **Cảnh báo hạn chót (Deadline):** Có {len(deadlines)} việc đến hạn trong 48 giờ tới: {deadline_names}.",
            {"count": len(deadlines), "deadlines": deadlines},
            ["Đã làm xong", "Dời hạn chót", "Xem việc hôm nay"],
        )

    if intent == "task.create":
        task = storage.add_task(user_id, clean_slots)
        return template_task_create({**clean_slots, "task_id": task["id"]})

    if intent == "task.complete":
        task = storage.update_task(user_id, clean_slots, "completed")
        return template_task_complete({**clean_slots, "task_id": task.get("id") if task else clean_slots.get("task_id")})

    if intent == "task.create_recurring":
        title = clean_slots.get("title", "thói quen mới")
        recurrence = clean_slots.get("recurrence", "theo lịch đã nói")
        task = storage.add_task(user_id, {**clean_slots, "title": title, "recurrence": recurrence})
        return (
            f"✅ Đã tạo công việc lặp lại '{title}' ({recurrence}).",
            {"task": task, "recurring": True},
            ["Xem việc hôm nay", "Tạo việc khác"],
        )

    if intent == "task.query_by_tag":
        keyword = clean_slots.get("keyword", clean_slots.get("title", "nhãn đã chọn"))
        tasks = storage.list_tasks(user_id, status="all", keyword=keyword)
        task_names = "; ".join(task.get("title", "Công việc") for task in tasks[:5]) or "không có việc phù hợp"
        return (
            f"📋 Tìm thấy {len(tasks)} công việc theo nhãn/từ khóa '{keyword}': {task_names}.",
            {"filter": "tag", "keyword": keyword, "tasks": tasks},
            ["Xem tất cả việc", "Tạo việc mới"],
        )

    if intent == "task.query_completed":
        tasks = storage.list_tasks(user_id, status="completed")
        task_names = "; ".join(task.get("title", "Công việc") for task in tasks[:5]) or "chưa có việc hoàn thành"
        return (
            f"✅ Có {len(tasks)} công việc đã hoàn thành: {task_names}.",
            {"filter": "completed", "tasks": tasks},
            ["Xem việc hôm nay", "Xem việc đang chờ"],
        )

    if intent == "task.schedule_event":
        task = storage.add_task(user_id, {**clean_slots, "is_event": True})
        return (
            f"📅 Đã lên lịch '{clean_slots.get('title', 'sự kiện mới')}' vào {clean_slots.get('start_time', 'thời gian đã nói')}.",
            {"event": task},
            ["Xem lịch hôm nay", "Tạo sự kiện khác"],
        )

    if intent == "task.reschedule":
        deadline = clean_slots.get("deadline") or clean_slots.get("new_deadline")
        if not deadline:
            return "Chưa dời lịch: vui lòng cho biết hạn chót mới cụ thể.", {"implemented": False}, []
        updates = {key: value for key, value in clean_slots.items() if key != "new_deadline"}
        updates["deadline"] = deadline
        task = storage.update_task(user_id, updates, "pending")
        if task is None:
            return "Chưa dời lịch: không tìm thấy công việc cần sửa.", {"implemented": False}, []
        return (
            f"🔄 Đã dời lịch '{task['title']}' sang {deadline}.",
            {"rescheduled_task": task},
            ["Xem việc hôm nay", "Dời việc khác"],
        )

    if intent == "task.cancel":
        task = storage.update_task(user_id, clean_slots, "cancelled")
        return (
            f"⏸️ Đã hủy/tạm hoãn công việc '{clean_slots.get('title', 'công việc')}' và giữ lại lịch sử.",
            {"cancelled_task": task or clean_slots},
            ["Xem việc hôm nay", "Tạo việc mới"],
        )

    if intent == "task.search":
        keyword = clean_slots.get("keyword", clean_slots.get("title", ""))
        tasks = storage.list_tasks(user_id, status="all", keyword=keyword)
        task_names = "; ".join(task.get("title", "Công việc") for task in tasks[:5]) or "không có việc phù hợp"
        return (
            f"🔎 Tìm thấy {len(tasks)} công việc theo từ khóa '{keyword}': {task_names}.",
            {"filter": "search", "keyword": keyword, "tasks": tasks},
            ["Xem việc hôm nay", "Tìm từ khóa khác"],
        )

    if intent == "task.delete":
        # This branch is reached only after HITL confirmation in the API.
        deleted = storage.delete_task(user_id, clean_slots)
        return (
            f"🗑️ Đã xóa công việc '{clean_slots.get('title', clean_slots.get('task_id', 'đã chọn'))}'." if deleted else "Không tìm thấy công việc để xóa.",
            {"deleted_task": deleted, "delete_proposal": clean_slots},
            ["Xem việc hôm nay", "Tạo việc mới"],
        )

    # 2. Finance Domain Templates & Calculators
    if intent in {"finance.get_balance", "finance.balance.query"}:
        summary = storage.summary(user_id)
        return (
            f"💰 Số dư khả dụng hiện tại: {format_currency(summary['balance'])}.",
            {"summary": {key: float(value) for key, value in summary.items()}},
            ["Ghi khoản chi", "Xem lịch sử giao dịch"],
        )

    if intent == "finance.query_debt":
        debts = storage.list_records("debts", user_id)
        debt_type = clean_slots.get("debt_type")
        if debt_type in {"lend", "borrow"}:
            debts = [debt for debt in debts if debt.get("debt_type") == debt_type]
        person = clean_slots.get("person")
        if person:
            person_lower = str(person).casefold()
            matches = [
                debt for debt in debts
                if person_lower in str(debt.get("person", "")).casefold()
            ]
            if matches:
                balance = sum(
                    (Decimal(str(debt.get("remaining_amount", debt.get("amount", "0")))) for debt in matches),
                    Decimal("0"),
                )
                message = f"🧾 Hiện có {len(matches)} khoản nợ liên quan đến {person}, còn {format_currency(balance)}."
            else:
                message = f"🤝 Hiện tại bạn và **{person}** không có khoản nợ nào trong sổ."
            return message, {"debts": matches, "filter": clean_slots, "count": len(matches)}, ["Xem ai nợ tôi", "Xem tôi nợ ai", "Ghi nợ mới", "Đã trả nợ"]

        total_lend = sum(
            (Decimal(str(debt.get("remaining_amount", debt.get("amount", "0")))) for debt in debts if debt.get("debt_type") == "lend"),
            Decimal("0"),
        )
        total_borrow = sum(
            (Decimal(str(debt.get("remaining_amount", debt.get("amount", "0")))) for debt in debts if debt.get("debt_type") == "borrow"),
            Decimal("0"),
        )
        return (
            f"🧾 Sổ nợ hiện có {len(debts)} khoản (cho vay: {format_currency(total_lend)}, vay: {format_currency(total_borrow)}).",
            {"debts": debts, "total_lend": float(total_lend), "total_borrow": float(total_borrow), "filter": clean_slots},
            ["Xem ai nợ tôi", "Xem tôi nợ ai", "Ghi nợ mới", "Đã trả nợ"],
        )

    if intent == "finance.split_bill":
        return template_finance_split_bill(clean_slots)

    if intent == "finance.pay_bill":
        payment = storage.add_transaction(user_id, amount=slots.get("amount", 0), transaction_type="expense", description=str(clean_slots.get("bill_name", "hóa đơn")), category="Hóa đơn", account=str(clean_slots.get("account", "default_account")))
        return (
            f"✅ Đã ghi nhận thanh toán hóa đơn {format_currency(slots.get('amount', 0))}.",
            {"bill_payment": payment},
            ["Xem số dư", "Xem lịch sử giao dịch"],
        )

    if intent in {"finance.add_expense", "finance.expense.create"}:
        amt = slots.get("amount", 0)
        note = slots.get("note") or slots.get("category", "chi tiêu")
        acc = slots.get("account", "Ví mặc định")
        transaction = storage.add_transaction(user_id, amount=amt, transaction_type="expense", description=str(note), category=str(slots.get("category", "Khác")), account=str(acc))
        formatted_amt = format_currency(amt)
        msg = f"Đã ghi nhận khoản chi {formatted_amt} cho '{note}' (Nguồn: {acc})."
        return msg, {"transaction_type": "expense", "recorded": transaction}, ["Xem số dư", "Ghi thêm khoản chi", "Lịch sử chi tiêu"]

    if intent in {"finance.add_income", "finance.income.create"}:
        amt = slots.get("amount", 0)
        source = slots.get("source", "khoản thu")
        transaction = storage.add_transaction(user_id, amount=amt, transaction_type="income", description=str(source), category="Thu nhập", account=str(slots.get("account", "default_account")))
        formatted_amt = format_currency(amt)
        msg = f"Đã ghi nhận khoản thu {formatted_amt} từ '{source}' vào tài khoản."
        return msg, {"transaction_type": "income", "recorded": transaction}, ["Xem số dư", "Ghi thêm thu nhập", "Báo cáo tài chính"]

    if intent == "finance.transfer":
        transfer = storage.add_transaction(user_id, amount=slots.get("amount", 0), transaction_type="transfer", description="Chuyển tiền", category="Chuyển khoản", account=str(clean_slots.get("to_account", "default_account")))
        return (
            f"💸 Đã chuẩn bị chuyển {format_currency(slots.get('amount', 0))} từ '{clean_slots.get('from_account', 'tài khoản nguồn')}' sang '{clean_slots.get('to_account', 'tài khoản đích')}'.",
            {"transfer": transfer, "requires_confirmation": True},
            ["Xác nhận chuyển", "Hủy bỏ"],
        )

    if intent == "finance.record_debt":
        debt = storage.add_record("debts", user_id, {**clean_slots, "amount": storage._money(slots.get("amount", 0)), "status": "open"})
        return (
            f"🧾 Đã ghi khoản nợ {format_currency(slots.get('amount', 0))} với '{clean_slots.get('person', 'người liên quan')}'.",
            {"debt": debt, "transaction_type": "debt"},
            ["Xem sổ nợ", "Ghi khoản nợ khác"],
        )

    if intent == "finance.debt_repay":
        amount = slots.get("amount")
        person = clean_slots.get("person")
        debt_type = clean_slots.get("debt_type")
        if amount is None:
            return "Bạn muốn trả bao nhiêu tiền?", {"needs_clarification": True, "missing_slot": "amount"}, []
        if not person:
            return "Bạn đang trả nợ cho ai?", {"needs_clarification": True, "missing_slot": "person"}, []
        if debt_type not in {"lend", "borrow"}:
            return "Đây là khoản bạn cho người đó vay hay bạn vay của họ?", {"needs_clarification": True, "missing_slot": "debt_type"}, []
        result = storage.repay_debt(user_id, str(person), str(debt_type), amount)
        if result is None:
            return (
                f"Không tìm thấy duy nhất một khoản nợ đang mở với {person}; chưa ghi nhận khoản trả.",
                {"needs_clarification": True, "missing_slot": "debt_type"},
                ["Người đó nợ tôi", "Tôi nợ người đó"],
            )
        if result.get("error") == "repayment_exceeds_balance":
            return (
                f"Số tiền trả vượt dư nợ còn lại {format_currency(Decimal(result['remaining_amount']))}; chưa ghi nhận.",
                {"implemented": False, "debt": result},
                [],
            )
        return (
            f"✅ Đã ghi nhận trả {format_currency(amount)}; dư nợ còn {format_currency(Decimal(result['debt']['amount']))}.",
            {"debt_repayment": result["repayment"], "debt": result["debt"]},
            ["Xem sổ nợ", "Ghi khoản trả khác"],
        )

    if intent == "finance.query_transactions":
        transactions = storage.list_transactions(user_id, category=clean_slots.get("category"), keyword=clean_slots.get("keyword"))
        time_range = str(clean_slots.get("time_range", "all"))
        now = datetime.now(timezone.utc)
        if time_range in {"today", "yesterday", "week"}:
            if time_range == "today":
                start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=1)
            elif time_range == "yesterday":
                end = now.replace(hour=0, minute=0, second=0, microsecond=0)
                start = end - timedelta(days=1)
            else:
                start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=7)
            transactions = [
                transaction for transaction in transactions
                if start <= datetime.fromisoformat(transaction["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc) < end
            ]
        transaction_summary = "; ".join(
            f"{item.get('description', 'Giao dịch')} ({format_currency(Decimal(item['amount']))})"
            for item in transactions[:5]
        ) or "không có giao dịch phù hợp"
        return (
            f"📊 Tìm thấy {len(transactions)} giao dịch: {transaction_summary}.",
            {"filter": "transactions", "query": clean_slots, "transactions": transactions},
            ["Xem số dư", "Lọc khoảng thời gian khác"],
        )

    if intent in {"finance.budget_plan", "finance.update_budget"}:
        limit_amount = slots.get("limit_amount", slots.get("amount"))
        if limit_amount is None:
            return (
                "Bạn muốn đặt hạn mức ngân sách là bao nhiêu?",
                {"needs_clarification": True, "missing_slot": "limit_amount"},
                [],
            )
        category = str(clean_slots.get("category") or "all")
        existing = next(
            (
                item for item in storage.list_records("budgets", user_id)
                if str(item.get("category", "")).casefold() == category.casefold()
            ),
            None,
        )
        values = {
            **clean_slots,
            "category": category,
            "limit_amount": storage._money(limit_amount),
            "status": "active",
        }
        budget = (
            storage.update_record("budgets", user_id, existing["id"], values)
            if existing is not None
            else storage.add_record("budgets", user_id, values)
        )
        action = "thiết lập" if intent == "finance.budget_plan" else "cập nhật"
        return (
            f"📌 Đã {action} ngân sách {format_currency(slots.get('limit_amount', slots.get('amount', 0)))} cho '{clean_slots.get('category', 'tất cả danh mục')}'.",
            {"budget": budget},
            ["Xem ngân sách", "Điều chỉnh ngân sách"],
        )

    if intent == "finance.savings_goal":
        goal = storage.add_record("savings_goals", user_id, {**clean_slots, "target_amount": storage._money(slots.get("target_amount", slots.get("amount", 0))), "current_amount": "0"})
        return (
            f"🎯 Đã tạo mục tiêu tiết kiệm '{clean_slots.get('goal_name', 'mục tiêu mới')}' với đích {format_currency(slots.get('target_amount', slots.get('amount', 0)))}.",
            {"savings_goal": goal, "requires_confirmation": True},
            ["Xem mục tiêu", "Tạo mục tiêu khác"],
        )

    if intent == "cross.bill_due_reminder":
        reminder = storage.add_record("reminders", user_id, clean_slots)
        return (
            f"⏰ Đã tạo nhắc hạn '{clean_slots.get('bill_name', 'hóa đơn')}' vào {clean_slots.get('due_date', 'thời hạn đã nói')}.",
            {"reminder": reminder},
            ["Xem deadline", "Tạo nhắc khác"],
        )

    if intent in {"finance.loan_installment_plan", "finance.loan.calculate"}:
        principal = Decimal(str(slots["principal"]))
        term_months = int(slots["term_months"])
        annual_rate = Decimal(str(slots["annual_rate"]))
        annual_rate_percent = annual_rate * 100 if annual_rate <= 1 else annual_rate
        amortization = calculate_loan_amortization(
            principal=principal,
            annual_interest_rate=annual_rate,
            months=term_months,
        )
        clean_amortization = {
            key: float(value) if isinstance(value, Decimal) else value
            for key, value in amortization.items()
            if key != "schedule"
        }
        plan = storage.add_record(
            "plans",
            user_id,
            {
                "kind": "loan_installment",
                "title": "Kế hoạch trả góp",
                **clean_amortization,
                "status": "calculated",
            },
        )
        msg = (
            f"Kế hoạch trả góp gói vay {format_currency(principal)} trong {term_months} tháng "
            f"(lãi suất {annual_rate_percent}%/năm): Trả hàng tháng khoảng "
            f"{format_currency(amortization['monthly_payment'])}."
        )
        return msg, {"loan_plan": clean_amortization, "saved_plan": plan}, ["Xem kế hoạch", "Tính gói vay khác"]

    # 3. System Domain Templates
    if intent == "system.greeting_summary":
        summary = storage.summary(user_id)
        tasks = storage.list_tasks(user_id, status="pending")
        return (
            f"Xin chào! Số dư hiện tại là {format_currency(summary['balance'])}, bạn có {len(tasks)} việc đang chờ.",
            {"summary": {key: float(value) for key, value in summary.items()}, "pending_tasks": tasks},
            ["Xem việc hôm nay", "Xem số dư", "Báo cáo tài chính"],
        )

    if intent == "system.help":
        return template_system_help()

    if intent == "system.undo":
        transactions = storage.list_transactions(user_id)
        if not transactions:
            return "Chưa có giao dịch nào có thể hoàn tác.", {"undo": False}, []
        latest = transactions[-1]
        return (
            f"Xác nhận hoàn tác giao dịch “{latest['description']}” trị giá {latest['amount']}?",
            {
                "undo": True,
                "requires_confirmation": True,
                "hitl_action": "transaction_delete",
                "hitl_payload": {"transaction_id": latest["id"]},
            },
            ["Xác nhận hoàn tác", "Giữ nguyên"],
        )

    if intent == "cross.plan_expense_task":
        budget = slots.get("budget", slots.get("amount"))
        if budget is None:
            return (
                "Bạn dự kiến chi bao nhiêu cho kế hoạch này?",
                {"needs_clarification": True, "missing_slot": "budget"},
                [],
            )
        title = str(
            clean_slots.get("event_name")
            or clean_slots.get("title")
            or "Kế hoạch chi tiêu"
        )
        plan = storage.add_record(
            "plans",
            user_id,
            {
                "kind": "expense_task",
                "title": title,
                "event_name": title,
                "budget": storage._money(budget),
                "status": "draft",
            },
        )
        return (
            f"🧭 Đã lưu kế hoạch “{title}” với ngân sách {format_currency(budget)}.",
            {"plan": plan},
            ["Lưu kế hoạch", "Tạo ngân sách"],
        )

    return f"⚠️ Intent '{intent}' chưa có executor đăng ký.", {"slots": clean_slots, "unhandled": True}, ["Trợ giúp"]


# ----------------- ENDPOINTS -----------------
@app.get("/")
def read_root():
    return {
        "service": "OnisAgent FastAPI Backend",
        "model": "Kev Decision Model (Fast Path)",
        "status": "ready" if state.kev_model else "model_not_loaded",
        "supported_intents": len(state.supported_intents),
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
@app.get("/api/v1/health", response_model=HealthResponse, tags=["Health"])
def health_check():
    """Check database connectivity, model state, and supported intent catalog."""
    try:
        with postgres.SessionLocal() as db:
            for table in ("users", "transactions", "tasks", "domain_records", "hitl_approvals"):
                db.execute(text(f"SELECT 1 FROM {table} LIMIT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable.",
        ) from exc

    model = get_kev_model()
    return HealthResponse(
        status="ok",
        version="1.0.0",
        database_connected=True,
        model_loaded=model is not None,
        supported_intents_count=len(state.supported_intents),
        intents=state.supported_intents,
    )


@app.post("/api/v1/intent/classify", response_model=ClassifyResponse, tags=["Kev Fast Path"])
def classify_intent(request: ClassifyRequest, authorization: str | None = Header(default=None)):
    """Fast sub-10ms intent classification testing endpoint for Web UI / Diagnostics."""
    model = get_kev_model()
    _resolve_user(authorization)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Kev Intent Classifier is not loaded.",
        )

    start = time.perf_counter()
    normalized_text = normalize_vietnamese_text(request.text)
    probs = model.predict_proba([normalized_text])[0]
    best_idx = int(np.argmax(probs))
    intent = model.classes_[best_idx]
    confidence = float(probs[best_idx])
    kev_confidence = confidence
    latency_ms = (time.perf_counter() - start) * 1000
    fast_override = False

    if _looks_like_greeting_summary(request.text):
        intent = "system.greeting_summary"
    elif _looks_like_cross_plan(request.text):
        intent = "cross.plan_expense_task"
    elif len(model.classes_) >= 100 and (resolved := resolve_100_intent(request.text)):
        intent = resolved
        fast_override = True
    elif _looks_like_budget_query(request.text):
        intent = "finance.query_budget"
        fast_override = True
    elif _looks_like_budget_plan(request.text):
        intent = "finance.budget_plan"
    elif _looks_like_task_plan(request.text):
        intent = "task.plan_schedule"
    elif _looks_like_task_today_query(request.text):
        intent = "task.query_today"

    if intent != model.classes_[best_idx]:
        if intent in model.classes_:
            confidence = float(probs[list(model.classes_).index(intent)])
        elif fast_override:
            confidence = kev_confidence = 1.0

    # If intent belongs to Reasoning Path OR confidence is lower than threshold
    REASONING_INTENTS = {
        "finance.financial_report",
        "task.plan_schedule",
        "system.general_chat",
    }
    is_reasoning_intent = (intent in REASONING_INTENTS)
    if kev_confidence < CONFIDENCE_THRESHOLD:
        route = "RAG_AGENT_PATH"
    elif intent in EXPANDED_READ_ONLY_INTENTS | NEW_100_INTENTS or (fast_override and not is_reasoning_intent):
        route = "FAST_PATH"
    elif is_reasoning_intent:
        route = "REASONING_PATH"
    else:
        route = "FAST_PATH"
    raw_slots = parse_slots_from_text(normalized_text, intent)

    return ClassifyResponse(
        intent=intent,
        confidence=round(confidence, 4),
        route=route,
        latency_ms=round(latency_ms, 2),
        raw_slots=raw_slots,
    )


@app.post("/api/v1/chat", response_model=ChatResponse, tags=["Chat Agent"])
def chat(request: ChatRequest, authorization: str | None = Header(default=None)):
    """Unified Chat Endpoint serving Flutter Web/Mobile clients.

    1. Kev Decision Classifier -> predicts intent & confidence.
    2. Heuristic/Regex Slot Extraction -> extracts raw slot values.
    3. SessionManager & SlotValidator -> handles multi-turn clarification.
    4. Fast Path, reasoning, or low-confidence RAG/tool execution.
    """
    model = get_kev_model()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Kev Intent Classifier is not loaded.",
        )

    auth_user = _resolve_user(authorization)
    user_id = auth_user["id"] if auth_user else request.user_id

    start = time.perf_counter()
    recent_history = state.session_manager.get_history(request.session_id, user_id)
    state.session_manager.append_message(
        session_id=request.session_id,
        user_id=user_id,
        role="user",
        content=request.text,
    )
    session = state.session_manager.get_session(request.session_id, user_id)

    # 1. Inference with Kev
    normalized_text = normalize_vietnamese_text(request.text)
    probs = model.predict_proba([normalized_text])[0]
    best_idx = int(np.argmax(probs))
    detected_intent = model.classes_[best_idx]
    confidence = float(probs[best_idx])
    kev_confidence = confidence

    intent_overridden = True
    if _looks_like_greeting_summary(normalized_text):
        detected_intent = "system.greeting_summary"
    elif _looks_like_cross_plan(normalized_text):
        detected_intent = "cross.plan_expense_task"
    elif len(model.classes_) >= 100 and (resolved := resolve_100_intent(request.text)):
        detected_intent = resolved
    elif _looks_like_budget_query(normalized_text):
        detected_intent = "finance.query_budget"
    elif _looks_like_budget_plan(normalized_text):
        detected_intent = "finance.budget_plan"
    elif _looks_like_task_plan(normalized_text):
        detected_intent = "task.plan_schedule"
    elif _looks_like_task_today_query(normalized_text):
        detected_intent = "task.query_today"
    else:
        intent_overridden = False

    if intent_overridden and detected_intent != model.classes_[best_idx]:
        if detected_intent in model.classes_:
            confidence = float(probs[list(model.classes_).index(detected_intent)])
        else:
            confidence = kev_confidence = 1.0

    # If the session is actively waiting for clarification and confidence is borderline,
    # respect the pending intent
    if (
        session.waiting_for_slot
        and len(normalized_text.split()) <= 5
        and normalized_text not in {"hủy", "hủy bỏ", "bỏ qua", "thôi"}
    ):
        active_intent = session.current_intent or detected_intent
    else:
        active_intent = detected_intent

    # If intent belongs to Reasoning Path OR confidence is lower than threshold
    REASONING_INTENTS = {
        "finance.financial_report",
        "task.plan_schedule",
        "system.general_chat",
    }
    is_reasoning_intent = (active_intent in REASONING_INTENTS)
    if kev_confidence < CONFIDENCE_THRESHOLD:
        route = "RAG_AGENT_PATH"
    elif active_intent in EXPANDED_READ_ONLY_INTENTS | NEW_100_INTENTS or (intent_overridden and not is_reasoning_intent):
        route = "FAST_PATH"
    elif is_reasoning_intent:
        route = "REASONING_PATH"
    else:
        route = "FAST_PATH"

    # 2. Extract raw slots from user input
    extracted_slots = parse_slots_from_text(normalized_text, active_intent)
    if session.waiting_for_slot:
        missing_slot = session.waiting_for_slot
        parsed_amount = extracted_slots.get("amount")
        if missing_slot in {"amount", "limit_amount", "target_amount", "principal"} and parsed_amount is not None:
            extracted_slots[missing_slot] = parsed_amount
        elif missing_slot == "duration_minutes":
            duration_match = re.search(r"(\d+(?:[.,]\d+)?)\s*(tiếng|giờ|phút)", normalized_text)
            if duration_match:
                duration = Decimal(duration_match.group(1).replace(",", "."))
                extracted_slots[missing_slot] = int(
                    duration * (60 if duration_match.group(2) in {"tiếng", "giờ"} else 1)
                )
        elif missing_slot == "threshold_percent":
            threshold_match = re.search(r"(\d{1,3})\s*(?:phần trăm|%)", normalized_text)
            if threshold_match:
                extracted_slots[missing_slot] = int(threshold_match.group(1))
        elif missing_slot == "debt_type":
            if any(phrase in normalized_text for phrase in ("người đó nợ tôi", "họ nợ tôi", "nợ tôi")):
                extracted_slots[missing_slot] = "lend"
            elif any(phrase in normalized_text for phrase in ("tôi nợ", "mình nợ", "tôi vay", "mình vay")):
                extracted_slots[missing_slot] = "borrow"
        elif missing_slot not in extracted_slots and missing_slot != "update_fields":
            answer = request.text.strip()
            aliases = {
                "transaction_name": ("transaction_query", "keyword", "description", "note", "title"),
                "budget_name": ("category", "name"),
                "goal_name": ("goal_name", "title", "name"),
                "parent_title": ("title", "parent_title"),
                "steps": ("steps_text",),
                "memory": ("memory",),
            }
            extracted_slots[missing_slot] = answer
            for alias in aliases.get(missing_slot, ()):
                extracted_slots[alias] = answer
    if request.slots:
        extracted_slots.update(request.slots)

    # If session is waiting for amount, handle pure numbers or quick reply click
    if session.waiting_for_slot == "amount" and "amount" not in extracted_slots:
        amt_match = parse_slots_from_text(f"chi {request.text}", "finance.add_expense")
        if "amount" in amt_match:
            extracted_slots["amount"] = amt_match["amount"]
        else:
            clean_num = re.sub(r"[^\d]", "", request.text)
            if clean_num:
                extracted_slots["amount"] = int(clean_num)

    if kev_confidence < CONFIDENCE_THRESHOLD:
        rag_slots = {
            key: float(value) if isinstance(value, Decimal) else value
            for key, value in extracted_slots.items()
        }
        return _run_rag_agent(
            request=request,
            user_id=user_id,
            intent=active_intent,
            confidence=kev_confidence,
            slots=rag_slots,
            history=recent_history,
            started_at=start,
        )

    # 3. Process turn with SessionManager & SlotValidator
    action_res = state.session_manager.process_turn(
        session_id=request.session_id,
        user_id=user_id,
        intent=active_intent,
        slots=extracted_slots,
    )

    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    # Convert Decimals to float/str for clean JSON serialization
    serializable_slots = {
        k: float(v) if isinstance(v, Decimal) else v
        for k, v in action_res.slots.items()
    }

    # 4. Handle response states
    if action_res.status == ExecutionStatus.FAILED:
        msg = action_res.message or "Thông tin chưa hợp lệ. Vui lòng kiểm tra lại."
        return _record_chat_response(
            ChatResponse(
                session_id=request.session_id,
                intent=action_res.intent,
                confidence=round(confidence, 4),
                route=route,
                status="FAILED",
                message=msg,
                reply=msg,
                slots=serializable_slots,
                latency_ms=latency_ms,
            ),
            request.session_id,
            user_id,
        )

    if action_res.status == ExecutionStatus.NEED_CLARIFICATION and route == "FAST_PATH":
        clar = action_res.clarification
        msg = clar.message if clar else "Vui lòng cung cấp thêm thông tin."
        return _record_chat_response(
            ChatResponse(
                session_id=request.session_id,
                intent=action_res.intent,
                confidence=round(confidence, 4),
                route=route,
                status="NEED_CLARIFICATION",
                message=msg,
                reply=msg,
                quick_replies=clar.quick_replies if clar else [],
                slots=serializable_slots,
                data=None,
                requires_hitl=False,
                latency_ms=latency_ms,
            ),
            request.session_id,
            user_id,
        )

    if action_res.status == ExecutionStatus.BLOCKED:
        msg = action_res.message or "Hành động này cần bạn xác nhận trước khi thực hiện."
        return _record_chat_response(
            ChatResponse(
                session_id=request.session_id,
                intent=action_res.intent,
                confidence=round(confidence, 4),
                route=route,
                status="BLOCKED",
                message=msg,
                reply=msg,
                quick_replies=["Xác nhận", "Hủy bỏ"],
                slots=serializable_slots,
                data=None,
                requires_hitl=True,
                latency_ms=latency_ms,
            ),
            request.session_id,
            user_id,
        )

    hitl_intents = {
        "finance.savings_goal",
        "finance.transfer",
    }
    if active_intent in hitl_intents and not request.user_confirmed:
        return _record_chat_response(
            ChatResponse(
                session_id=request.session_id,
                intent=action_res.intent,
                confidence=round(confidence, 4),
                route=route,
                status="BLOCKED",
                message="Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.",
                reply="Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.",
                quick_replies=["Xác nhận", "Hủy bỏ"],
                slots=serializable_slots,
                data={"requires_approval": True, "idempotency_key": request.idempotency_key},
                requires_hitl=True,
                latency_ms=latency_ms,
            ),
            request.session_id,
            user_id,
        )

    # 5. Reasoning Path (System 2: Ollama Local LLM)
    if route == "REASONING_PATH":
        if active_intent == "system.general_chat":
            llm_reply = ollama_client.generate_reasoning_response(
                prompt=request.text,
                voice_mode=request.response_mode == "voice",
                history=recent_history,
            )
            return _record_chat_response(
                ChatResponse(
                    session_id=request.session_id,
                    intent=active_intent,
                    confidence=round(confidence, 4),
                    route="REASONING_PATH",
                    status="READY",
                    message=llm_reply,
                    reply=llm_reply,
                    quick_replies=["Ghi chi tiêu", "Thêm công việc"],
                    slots={},
                    data={"provider": "ollama", "model": ollama_client.model, "branch": "GENERAL_CHAT"},
                    requires_hitl=False,
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                ),
                request.session_id,
                user_id,
            )

        summary = storage.summary(user_id)
        pending_tasks = storage.list_tasks(user_id, status="pending")
        debts = storage.list_records("debts", user_id)
        reasoning_context = {
            "intent": active_intent,
            "confidence": round(confidence, 4),
            "slots": serializable_slots,
            "current_balance": float(summary["balance"]),
            "monthly_income": float(summary["income"]),
            "monthly_expense": float(summary["expense"]),
            "pending_tasks": pending_tasks,
            "debts": debts,
        }

        custom_system_prompt = None
        reasoning_chips = ["Xem báo cáo chi tiết", "Lập kế hoạch hành động", "Đặt mục tiêu tài chính"]

        llm_reply = ollama_client.generate_reasoning_response(
            prompt=request.text,
            system_prompt=custom_system_prompt,
            context=reasoning_context,
            voice_mode=request.response_mode == "voice",
            history=recent_history,
        )

        total_latency_ms = round((time.perf_counter() - start) * 1000, 2)

        return _record_chat_response(
            ChatResponse(
                session_id=request.session_id,
                intent=action_res.intent,
                confidence=round(confidence, 4),
                route="REASONING_PATH",
                status="READY",
                message=llm_reply,
                reply=llm_reply,
                quick_replies=reasoning_chips,
                slots=serializable_slots,
                data={"reasoning_context": reasoning_context, "provider": "ollama", "model": ollama_client.model},
                requires_hitl=False,
                latency_ms=total_latency_ms,
            ),
            request.session_id,
            user_id,
        )

    # Status is READY -> Execute deterministic action
    reply_msg, reply_data, action_chips = execute_fast_path_action(action_res.intent, action_res.slots, user_id)
    if reply_data and reply_data.get("needs_clarification") is True:
        missing_slot = str(reply_data.get("missing_slot", ""))
        if missing_slot:
            state.session_manager.save_pending_intent(
                request.session_id,
                user_id,
                action_res.intent,
                action_res.slots,
                missing_slot,
            )

    return _record_chat_response(
        ChatResponse(
            session_id=request.session_id,
            intent=action_res.intent,
            confidence=round(confidence, 4),
            route=route,
            status=(
                "NEED_CLARIFICATION"
                if reply_data and reply_data.get("needs_clarification") is True
                else "BLOCKED"
                if reply_data and reply_data.get("requires_confirmation") is True
                else "FAILED"
                if reply_data and reply_data.get("implemented") is False
                else "READY"
            ),
            message=reply_msg,
            reply=reply_msg,
            quick_replies=action_chips,
            slots=serializable_slots,
            data=reply_data,
            requires_hitl=action_res.requires_hitl
            or bool(reply_data and reply_data.get("requires_confirmation") is True),
            latency_ms=latency_ms,
        ),
        request.session_id,
        user_id,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
