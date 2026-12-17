"""FastAPI Server for OnisAgent Backend.

Provides production-ready RESTful endpoints connecting:
- Kev advisory intent predictions
- Ollama schema-based tool agent
- User-scoped database and Decimal tools
- Full API for Flutter Web and Mobile clients
"""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import logging
from pathlib import Path
import time
import os
from typing import Any, Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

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
from src.engine.slot_validator import SlotValidator
from src.schemas.base import ExecutionStatus
from src.config import load_settings
from src.engine.expanded_intents import EXPANDED_READ_ONLY_INTENTS, execute_expanded_intent
from src.engine.intent_100 import NEW_100_INTENTS, execute_intent_100
from src.database.domain_storage import DomainStorage
from src.tools.calculator import calculate_loan_amortization
from src.database import postgres
from src.models import auth_models, domain_models  # noqa: F401 - register SQLAlchemy tables
from src.api_auth import router as auth_router
from src.models.auth_models import AuthUser
from src.security import verify_access_token
from src.utils.vietnamese_normalizer import (
    normalize_vietnamese_text,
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
logger = logging.getLogger(__name__)
CONFIDENCE_THRESHOLD = 0.75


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
    route: str  # KEV_INTENT_PATH or LLM_INTENT_PATH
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
        if result["error"] == "insufficient_funds":
            raise HTTPException(
                status_code=409,
                detail=f"Số dư {format_currency(Decimal(result['balance']))} không đủ để trả khoản này; khoản nợ chưa thay đổi.",
            )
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
    if response.status == "READY":
        followups = {
            "finance.get_balance": [
                "Tôi đã chi những khoản nào?",
                "Liệt kê toàn bộ lịch sử giao dịch của tôi.",
            ],
            "finance.query_expense": [
                "Số dư hiện tại của tôi là bao nhiêu?",
                "Liệt kê toàn bộ lịch sử giao dịch của tôi.",
            ],
            "finance.query_income": [
                "Số dư hiện tại của tôi là bao nhiêu?",
                "Liệt kê toàn bộ lịch sử giao dịch của tôi.",
            ],
            "finance.query_transactions": [
                "Tôi đã chi những khoản nào?",
                "Số dư hiện tại của tôi là bao nhiêu?",
            ],
            "finance.query_debt": [
                "Liệt kê lịch sử trả nợ của tôi.",
                "Số dư hiện tại của tôi là bao nhiêu?",
            ],
            "finance.record_debt": [
                "Tôi đang nợ ai?",
                "Liệt kê lịch sử trả nợ của tôi.",
            ],
            "finance.debt_repay": [
                "Tôi đang nợ ai?",
                "Liệt kê lịch sử trả nợ của tôi.",
            ],
            "task.query_today": [
                "Liệt kê các việc đã hoàn thành.",
            ],
            "task.create": [
                "Hôm nay tôi có task gì?",
            ],
            "task.complete": [
                "Liệt kê các việc đã hoàn thành.",
            ],
        }
        response.quick_replies = followups.get(response.intent, [])
    else:
        response.quick_replies = []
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
        "kev_prediction": intent,
        "kev_confidence": round(confidence, 4),
        "kev_is_advisory_only": True,
        "current_datetime": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
        "explicit_user_slots": request.slots or {},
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
        "kev_prediction": intent,
        "kev_confidence": round(confidence, 4),
        "intent_source": "tool_agent",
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
            intent=(
                f"tool.{result['tool_results'][-1]['tool']}"
                if result.get("tool_results")
                else "llm.response"
            ),
            confidence=0.0,
            route="LLM_TOOL_PATH",
            status=response_status,
            message=reply,
            reply=reply,
            quick_replies=["Xem dữ liệu đã lưu", "Hỏi lại"],
            slots=slots or {},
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
        if result.get("error") == "insufficient_funds":
            return (
                f"Số dư hiện có {format_currency(Decimal(result['balance']))} không đủ để trả khoản này; chưa ghi nhận và dư nợ chưa thay đổi.",
                {"implemented": False, "insufficient_funds": True, "balance": result["balance"]},
                ["Xem giao dịch", "Ghi số dư/các khoản thu"],
            )
        return (
            f"✅ Đã ghi nhận {('trả' if debt_type == 'borrow' else 'thu hồi')} {format_currency(amount)}; dư nợ còn {format_currency(Decimal(result['debt']['amount']))}. Số dư mới: {format_currency(Decimal(result['balance']))}.",
            {"debt_repayment": result["repayment"], "debt": result["debt"], "transaction": result["transaction"], "balance": result["balance"]},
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
            if intent == "finance.budget_plan":
                summary = storage.summary(user_id)
                balance = summary["balance"]
                if balance <= 0:
                    return (
                        "Số dư đã ghi không còn dương. Bạn hãy kiểm tra giao dịch trước khi lập kế hoạch chi tiêu.",
                        {"plan_proposal": {"available_balance": str(balance), "period": "tháng này"}},
                        ["Xem giao dịch", "Cập nhật số dư"],
                    )
                expenses_by_category: dict[str, Decimal] = {}
                for transaction in storage.list_transactions(user_id):
                    if transaction["type"] == "expense":
                        category_name = str(transaction.get("category") or "Khác")
                        expenses_by_category[category_name] = (
                            expenses_by_category.get(category_name, Decimal(0))
                            + Decimal(str(transaction["amount"]))
                        )
                plan_context = {
                    "available_balance_vnd": str(balance),
                    "period": "tháng này",
                    "recorded_expenses_by_category_vnd": {
                        category_name: str(amount)
                        for category_name, amount in expenses_by_category.items()
                    },
                }
                if len(expenses_by_category) < 2 and not storage.list_records("budgets", user_id):
                    return (
                        f"Số dư đã ghi: {format_currency(balance)}. "
                        "Mình chưa có đủ khoản chi cố định và ưu tiên để phân bổ đáng tin cậy. "
                        "Tháng này bạn cần dành tiền cho những khoản nào, và muốn để dành bao nhiêu?",
                        {
                            "plan_proposal": plan_context,
                            "saved": False,
                            "needs_clarification": True,
                            "missing_slot": "spending_priorities",
                        },
                        ["Mở Kế hoạch tài chính", "Xem giao dịch"],
                    )
                proposal = ollama_client.generate_reasoning_response(
                    prompt=(
                        "Hãy đề xuất kế hoạch chi tiêu tháng này từ số dư đã ghi. "
                        "Nêu rõ đây là bản nháp để người dùng chỉnh sửa; "
                        "tổng khoản phân bổ không vượt available_balance_vnd. "
                        "Nếu thiếu mục tiêu hoặc khoản cố định, nêu giả định và hỏi người dùng."
                    ),
                    context=plan_context,
                )
                return (
                    f"Số dư đã ghi: {format_currency(balance)}. {proposal}",
                    {"plan_proposal": plan_context, "saved": False},
                    ["Mở Kế hoạch tài chính", "Xem giao dịch"],
                )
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
        "model": "Ollama schema-based tool agent",
        "status": "ready",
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
    latency_ms = (time.perf_counter() - start) * 1000
    # This endpoint reports Kev only; chat uses the LLM tool agent.
    route = "KEV_INTENT_PATH" if confidence >= CONFIDENCE_THRESHOLD else "LLM_INTENT_PATH"
    raw_slots: dict[str, Any] = {}

    return ClassifyResponse(
        intent=intent,
        confidence=round(confidence, 4),
        route=route,
        latency_ms=round(latency_ms, 2),
        raw_slots=raw_slots,
    )


@app.post("/api/v1/chat", response_model=ChatResponse, tags=["Chat Agent"])
def chat(request: ChatRequest, authorization: str | None = Header(default=None)):
    """Dispatch confident Kev intents; let the LLM choose on low confidence."""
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

    # 1. Inference with Kev
    model = get_kev_model()
    detected_intent = "unknown"
    confidence = 0.0
    if model is None:
        raise HTTPException(status_code=503, detail="Kev Intent Classifier is not loaded.")
    if model is not None:
        normalized_text = normalize_vietnamese_text(request.text)
        probs = model.predict_proba([normalized_text])[0]
        best_idx = int(np.argmax(probs))
        detected_intent = model.classes_[best_idx]
        confidence = float(probs[best_idx])
    route = "KEV_INTENT_PATH"
    if confidence < CONFIDENCE_THRESHOLD:
        route = "LLM_INTENT_PATH"
        try:
            detected_intent = ollama_client.select_intent(
                request.text, [*model.classes_, "task.set_alarm"], recent_history,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=503, detail="Không thể suy luận intent.") from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail="Intent do mô hình chọn không hợp lệ.") from exc
    if detected_intent:
        try:
            extracted = ollama_client.extract_intent_slots(
                request.text, detected_intent, recent_history,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=503, detail="Không thể trích tham số cho intent.") from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail="Tham số intent không hợp lệ.") from exc
        extracted.update(request.slots or {})
        if detected_intent == "task.set_alarm":
            duration = extracted.get("duration_minutes")
            hour = extracted.get("hour")
            minute = extracted.get("minute", 0)
            try:
                valid_duration = duration is not None and 0 < int(duration) <= 1440
                valid_clock = hour is not None and 0 <= int(hour) <= 23 and 0 <= int(minute) <= 59
            except (TypeError, ValueError):
                valid_duration = valid_clock = False
            if not (valid_duration or valid_clock):
                reply = "Bạn muốn báo thức lúc mấy giờ, hoặc sau bao nhiêu phút?"
                return _record_chat_response(ChatResponse(
                    session_id=request.session_id, intent=detected_intent,
                    confidence=round(confidence, 4), route=route,
                    status="NEED_CLARIFICATION", message=reply, reply=reply,
                    slots=extracted,
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                ), request.session_id, user_id)
            alarm_request = {"label": str(extracted.get("label") or "Báo thức Onis")}
            if valid_duration:
                alarm_request["duration_minutes"] = int(duration)
                description = f"sau {duration} phút"
            else:
                alarm_request.update(hour=int(hour), minute=int(minute))
                description = f"lúc {int(hour):02d}:{int(minute):02d}"
            reply = f"Đang cài báo thức {description} trên điện thoại."
            return _record_chat_response(ChatResponse(
                session_id=request.session_id, intent=detected_intent,
                confidence=round(confidence, 4), route=route,
                status="READY", message=reply, reply=reply,
                slots=extracted, data={"alarm_request": alarm_request},
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
            ), request.session_id, user_id)
        action = SlotValidator.validate(detected_intent, extracted)
        action_slots = action.slots or extracted
        if detected_intent in {"finance.record_debt", "finance.debt_repay"} and action_slots.get("debt_type") not in {"lend", "borrow"}:
            reply = "Đây là khoản bạn vay của người đó hay bạn cho họ vay?"
            return _record_chat_response(ChatResponse(
                session_id=request.session_id, intent=detected_intent,
                confidence=round(confidence, 4), route=route,
                status="NEED_CLARIFICATION", message=reply, reply=reply,
                slots=action_slots, latency_ms=round((time.perf_counter() - start) * 1000, 2),
            ), request.session_id, user_id)
        if action.status != ExecutionStatus.READY:
            reply = (
                action.clarification.message if action.clarification
                else action.message or "Vui lòng bổ sung thông tin cần thiết."
            )
            return _record_chat_response(ChatResponse(
                session_id=request.session_id, intent=detected_intent,
                confidence=round(confidence, 4), route=route,
                status="NEED_CLARIFICATION" if action.status == ExecutionStatus.NEED_CLARIFICATION else "FAILED",
                message=reply, reply=reply, slots=action_slots,
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
            ), request.session_id, user_id)
        if detected_intent in {"system.general_chat", "task.plan_schedule", "finance.financial_report"}:
            context = {"intent": detected_intent, "slots": action_slots}
            if detected_intent != "system.general_chat":
                context["summary"] = {key: str(value) for key, value in storage.summary(user_id).items()}
                context["tasks"] = storage.list_tasks(user_id, status="pending")[-10:]
            reply = ollama_client.generate_reasoning_response(
                request.text, context=context, history=recent_history,
                voice_mode=request.response_mode == "voice",
            )
            return _record_chat_response(ChatResponse(
                session_id=request.session_id, intent=detected_intent,
                confidence=round(confidence, 4), route=route, status="READY",
                message=reply, reply=reply, slots=action_slots,
                data={"provider": "ollama", "intent_source": "kev" if route == "KEV_INTENT_PATH" else "llm"},
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
            ), request.session_id, user_id)
        approval_actions = {
            "task.delete": "task_delete",
            "finance.transfer": "transfer",
            "finance.savings_goal": "savings_create",
            "finance.loan_installment_plan": "loan_apply",
            "finance.loan.calculate": "loan_apply",
        }
        if detected_intent in approval_actions:
            reply = "Hãy xác nhận thao tác trước khi ghi dữ liệu."
            return _record_chat_response(ChatResponse(
                session_id=request.session_id, intent=detected_intent,
                confidence=round(confidence, 4), route=route,
                status="BLOCKED", message=reply, reply=reply, slots=action_slots,
                data={
                    "requires_confirmation": True,
                    "hitl_action": approval_actions[detected_intent],
                    "hitl_payload": action_slots,
                    "idempotency_key": request.idempotency_key or uuid4().hex,
                },
                requires_hitl=True, latency_ms=round((time.perf_counter() - start) * 1000, 2),
            ), request.session_id, user_id)
        reply, data, quick_replies = execute_fast_path_action(detected_intent, action_slots, user_id)
        response_status = (
            "NEED_CLARIFICATION" if data and data.get("needs_clarification")
            else "FAILED" if data and (data.get("implemented") is False or data.get("unhandled"))
            else "READY"
        )
        if data and data.get("requires_confirmation") and not request.user_confirmed:
            response_status = "BLOCKED"
        return _record_chat_response(ChatResponse(
            session_id=request.session_id, intent=detected_intent,
            confidence=round(confidence, 4), route=route,
            status=response_status, message=reply, reply=reply,
            quick_replies=quick_replies, slots=action_slots, data=data,
            requires_hitl=response_status == "BLOCKED",
            latency_ms=round((time.perf_counter() - start) * 1000, 2),
        ), request.session_id, user_id)



if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
