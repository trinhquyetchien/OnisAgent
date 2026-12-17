"""Ollama Local LLM client for OnisAgent Reasoning Path (System 2).

Connects to local Ollama instance (default: qwen2.5:3b at http://127.0.0.1:11434).
Provides in-depth financial advisory, Eisenhower schedule planning,
and complex multi-step reasoning with zero external API cost.
"""

import json
import logging
from datetime import date, datetime
from typing import Any, Callable
from zoneinfo import ZoneInfo
import httpx

from src.config import load_settings
from src.agents.prompts import (
    FINANCE_EXTRACTOR_PROMPT,
    RESPONSE_GENERATOR_PROMPT,
    TASK_EXTRACTOR_PROMPT,
)

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM_PROMPT = RESPONSE_GENERATOR_PROMPT
VOICE_RESPONSE_INSTRUCTIONS = """Đây là phản hồi thoại: trả lời bằng tiếng Việt tự nhiên, không dùng markdown, tối đa 2 câu ngắn. Nêu kết quả trước; không đọc lại toàn bộ dữ liệu ngữ cảnh."""
MAX_HISTORY_MESSAGES = 6
MAX_CONTEXT_CHARS = 2400
MAX_AGENT_TOOL_ROUNDS = 4


class OllamaClient:
    """HTTP client wrapper for Ollama local inference."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        try:
            settings = load_settings()
            self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
            self.model = model or settings.ollama_model
            self.timeout = (
                timeout
                if timeout is not None
                else settings.ollama_timeout_seconds
            )
        except Exception:
            self.base_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
            self.model = model or "qwen2.5:3b"
            self.timeout = timeout if timeout is not None else 60.0

    def is_available(self) -> bool:
        """Check if local Ollama server is running and reachable."""
        try:
            with httpx.Client(timeout=2.0) as client:
                res = client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception:
            return False

    def _structured_reply(
        self, messages: list[dict[str, str]], *, num_ctx: int,
        validator: Callable[[Any], bool],
    ) -> Any:
        """Retry one malformed model answer before failing the chat request."""
        for attempt in range(2):
            request_messages = list(messages)
            if attempt:
                request_messages.append({
                    "role": "user",
                    "content": "Câu trả lời trước không hợp lệ. Chỉ trả JSON đúng cấu trúc và giá trị được yêu cầu.",
                })
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(f"{self.base_url}/api/chat", json={
                    "model": self.model, "messages": request_messages,
                    "format": "json", "stream": False,
                    "options": {"temperature": 0.0, "num_ctx": num_ctx},
                })
                response.raise_for_status()
            try:
                parsed = json.loads(response.json()["message"]["content"])
            except (KeyError, TypeError, ValueError):
                logger.warning("Ollama returned malformed structured JSON (attempt %s/2)", attempt + 1)
                continue
            if validator(parsed):
                return parsed
            logger.warning("Ollama returned invalid structured data (attempt %s/2)", attempt + 1)
        raise RuntimeError("Invalid structured model response after retry")

    def extract_intent_slots(
        self, prompt: str, intent: str, history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Extract parameters for a fixed Kev intent without reclassifying it."""
        slot_keys = {
            "finance.query_expense": (),
            "finance.query_income": (),
            "finance.query_transactions": ("category", "keyword", "time_range"),
            "finance.query_debt": ("person", "debt_type"),
            "finance.budget_plan": ("limit_amount", "amount", "category", "period"),
            "task.set_alarm": ("hour", "minute", "duration_minutes", "label"),
        }.get(intent)
        if slot_keys == ():
            return {}
        allowed_keys = slot_keys or (
            "amount", "category", "note", "source", "person", "debt_type",
            "title", "deadline", "keyword", "transaction_id", "task_id",
            "goal_name", "target_amount", "principal", "annual_rate",
            "term_months", "from_account", "to_account", "limit_amount",
        )
        messages = [{
            "role": "system",
            "content": (
                'Trích tham số cho intent đã cố định. Chỉ trả JSON dạng {"slots":{}}. '
                "Chỉ thêm trường được nêu rõ; không tự tạo bộ lọc hay chép câu hỏi vào keyword. "
                "Bỏ qua trường không có giá trị. Số tiền là VND; 35k = 35000. "
                "Diễn giải ngày tương đối theo current_datetime. "
                "debt_type: borrow khi người dùng nợ người khác, lend khi người khác nợ người dùng. "
                "Với task.set_alarm: 'lúc 7 giờ 30' -> hour=7, minute=30; "
                "'sau 15 phút' -> duration_minutes=15; 'sau 2 giờ' -> duration_minutes=120. "
                "Không tự đoán giờ hoặc khoảng chờ nếu người dùng không nói. "
                f"Các trường được phép: {', '.join(allowed_keys)}."
            ),
        }]
        messages.extend(self._recent_history(history))
        messages.append({"role": "user", "content": json.dumps({
            "intent": intent, "text": prompt,
            "current_datetime": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
        }, ensure_ascii=False)})
        parsed = self._structured_reply(
            messages, num_ctx=2048,
            validator=lambda value: isinstance(value, dict)
            and isinstance(value.get("slots", value), dict),
        )
        slots = parsed.get("slots", parsed) if isinstance(parsed, dict) else None
        if not isinstance(slots, dict):
            raise RuntimeError("Invalid structured slot extraction")
        cleaned = {
            key: value for key, value in slots.items()
            if key in allowed_keys and value not in (None, "")
        }
        if intent == "finance.query_transactions":
            # Optional filters must be grounded in the user's words. Dropping a
            # doubtful filter returns the full history instead of a false zero.
            for key in ("category", "keyword"):
                value = cleaned.get(key)
                if not isinstance(value, str) or value.casefold() not in prompt.casefold():
                    cleaned.pop(key, None)
            if cleaned.get("time_range") not in {"today", "yesterday", "week"}:
                cleaned.pop("time_range", None)
        return cleaned

    def select_intent(
        self, prompt: str, allowed_intents: list[str],
        history: list[dict[str, str]] | None = None,
    ) -> str:
        """Choose one catalog intent when Kev is below the routing threshold."""
        messages = [{
            "role": "system",
            "content": (
                "Chọn đúng một intent để xử lý yêu cầu tiếng Việt. Chỉ trả JSON "
                '{"intent":"<tên intent>"}. Không tạo tên ngoài danh sách. '
                "Nếu người dùng hỏi, chọn intent đọc; nếu yêu cầu ghi, chọn intent ghi. "
                "finance.query_expense = các khoản chi đã ghi (ví dụ 'tôi đã chi gì'); "
                "finance.query_transactions = lịch sử mọi giao dịch thu, chi, chuyển tiền; "
                "finance.query_income = các khoản thu đã ghi; "
                "finance.query_debt_repayments = chỉ lịch sử trả nợ; "
                "finance.query_savings_contributions = chỉ lịch sử góp quỹ. "
                "Không chọn intent tiết kiệm hoặc nợ nếu chỉ hỏi lịch sử giao dịch. "
                "finance.budget_plan = lập kế hoạch chi tiêu từ số dư hiện có hoặc đặt hạn mức mới; "
                "task.set_alarm = đặt báo thức thật vào giờ cụ thể hoặc hẹn giờ sau một khoảng thời gian; "
                "nếu người dùng muốn lên kế hoạch, không chọn finance.get_balance chỉ vì có từ số dư. "
                f"Danh sách: {json.dumps(allowed_intents, ensure_ascii=False)}"
            ),
        }]
        messages.extend(self._recent_history(history))
        messages.append({"role": "user", "content": prompt})
        parsed = self._structured_reply(
            messages, num_ctx=4096,
            validator=lambda value: isinstance(value, dict)
            and value.get("intent") in allowed_intents,
        )
        return parsed["intent"]

    def generate_reasoning_response(
        self,
        prompt: str,
        system_prompt: str | None = None,
        context: dict[str, Any] | None = None,
        voice_mode: bool = False,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        """Send prompt to local Ollama model with context.

        Args:
            prompt: User request or analysis goal.
            system_prompt: Optional custom system instructions.
            context: Contextual financial/task metrics to ground the LLM.

        Returns:
            Reasoned response string in Vietnamese.
        """
        sys_instructions = DEFAULT_SYSTEM_PROMPT
        if system_prompt:
            sys_instructions = f"{sys_instructions}\n\n{system_prompt}"
        if voice_mode:
            sys_instructions = f"{sys_instructions}\n\n{VOICE_RESPONSE_INSTRUCTIONS}"

        user_content = prompt
        if context:
            context_str = json.dumps(
                self._bounded_context(context),
                ensure_ascii=False,
                separators=(",", ":"),
            )
            user_content = (
                f"### DỮ LIỆU NGỮ CẢNH (CONTEXT DATA):\n{context_str}\n\n"
                f"### YÊU CẦU NGƯỜI DÙNG:\n{prompt}"
            )

        messages = [{"role": "system", "content": sys_instructions}]
        messages.extend(self._recent_history(history))
        messages.append({"role": "user", "content": user_content})
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0.4,
                "top_p": 0.9,
                "num_ctx": 2048,
            },
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                if response.status_code == 200:
                    data = response.json()
                    message = data.get("message", {}).get("content", "").strip()
                    if message:
                        return message
        except Exception as exc:
            logger.warning("Ollama call failed or timed out (%s). No synthetic response will be returned.", exc)

        return self._generate_unavailable_response(context)

    def generate_agent_response(
        self,
        prompt: str,
        *,
        system_prompt: str,
        context: dict[str, Any],
        tools: list[dict[str, Any]],
        tool_executor: Callable[[str, dict[str, Any]], dict[str, Any]],
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Run a bounded Ollama tool loop and return only observed tool outcomes."""
        context_str = json.dumps(
            self._bounded_context(context),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self._recent_history(history))
        messages.append(
            {
                "role": "user",
                "content": (
                    f"### NGỮ CẢNH TRUY XUẤT VÀ THÔNG TIN PHIÊN:\n{context_str}\n\n"
                    f"### YÊU CẦU:\n{prompt}"
                ),
            }
        )
        tool_results: list[dict[str, Any]] = []
        tool_rounds = 0
        empty_reply_retried = False
        while tool_rounds <= MAX_AGENT_TOOL_ROUNDS:
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.post(
                        f"{self.base_url}/api/chat",
                        json={
                            "model": self.model,
                            "messages": messages,
                            "tools": tools,
                            "stream": False,
                            "keep_alive": "5m",
                            "options": {
                                "temperature": 0.1,
                                "num_ctx": 4096,
                                "num_predict": 256,
                            },
                        },
                    )
                    response.raise_for_status()
                    response_data = response.json()
                    message = response_data.get("message")
            except httpx.HTTPError as exc:
                logger.error("Ollama RAG/tool request failed: %s", exc)
                raise
            if not isinstance(message, dict):
                raise RuntimeError("Ollama returned a malformed tool response.")

            calls = message.get("tool_calls") or []
            if not calls:
                reply = str(message.get("content") or "").strip()
                if not reply:
                    if not empty_reply_retried:
                        logger.warning("Ollama returned an empty RAG reply; retrying once.")
                        messages.append(
                            {
                                "role": "user",
                                "content": (
                                    "Phản hồi trước chưa có nội dung. Hãy trả lời bằng tiếng Việt; "
                                    "nếu thiếu dữ liệu, hãy hỏi lại ngắn gọn."
                                ),
                            }
                        )
                        empty_reply_retried = True
                        continue
                    raise RuntimeError(
                        "Ollama returned neither a reply nor a tool call "
                        f"(done_reason={response_data.get('done_reason')!r})."
                    )
                return {"reply": reply, "tool_results": tool_results}

            if tool_rounds >= MAX_AGENT_TOOL_ROUNDS:
                raise RuntimeError("Ollama exceeded the allowed number of tool rounds.")
            tool_rounds += 1
            messages.append(message)
            for call in calls:
                function = call.get("function") if isinstance(call, dict) else None
                if not isinstance(function, dict):
                    raise RuntimeError("Ollama returned a malformed tool call.")
                name = function.get("name")
                arguments = function.get("arguments", {})
                if not isinstance(name, str) or not isinstance(arguments, dict):
                    raise RuntimeError("Ollama returned invalid tool arguments.")
                try:
                    result = tool_executor(name, arguments)
                except ValueError as exc:
                    result = {"error": str(exc), "operation_completed": False}
                if result.get("requires_confirmation") is True:
                    confirmation = result.get("confirmation")
                    if not isinstance(confirmation, dict):
                        raise RuntimeError("Confirmation tool result is malformed.")
                    return {
                        "reply": str(confirmation["message"]),
                        "tool_results": tool_results,
                        "confirmation": confirmation,
                    }
                tool_results.append({"tool": name, "result": result})
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": name,
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    }
                )
        raise RuntimeError("Ollama exceeded the allowed number of tool rounds.")

    def extract_entities(
        self,
        text: str,
        *,
        domain: str,
        current_time: datetime | None = None,
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Extract a finance/task JSON draft; never execute the proposed action."""
        if domain not in {"finance", "task"}:
            raise ValueError("domain must be 'finance' or 'task'.")

        fallback = self._empty_extraction(domain, "invalid_or_unavailable_model_output")
        system_prompt = FINANCE_EXTRACTOR_PROMPT if domain == "finance" else TASK_EXTRACTOR_PROMPT
        user_content = json.dumps(
            {
                "current_time": (current_time or datetime.now()).isoformat(),
                "recent_history": self._recent_history(history),
                "user_text": text,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "format": "json",
            "stream": False,
            "keep_alive": "5m",
            "options": {"temperature": 0.1, "num_ctx": 2048},
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                content = response.json().get("message", {}).get("content", "")
            parsed = json.loads(content)
        except (httpx.HTTPError, json.JSONDecodeError, TypeError, ValueError, AttributeError) as exc:
            logger.warning("Ollama entity extraction failed (%s). Returning clarification-safe result.", exc)
            return fallback
        return self._validate_extraction(parsed, domain, fallback)

    @staticmethod
    def _recent_history(history: list[dict[str, str]] | None) -> list[dict[str, str]]:
        if not history:
            return []
        valid = [
            {"role": item["role"], "content": item["content"][:250]}
            for item in history
            if isinstance(item, dict)
            and item.get("role") in {"user", "assistant"}
            and isinstance(item.get("content"), str)
        ]
        return valid[-MAX_HISTORY_MESSAGES:]

    @staticmethod
    def _bounded_context(context: dict[str, Any]) -> dict[str, Any]:
        def compact(value: Any, depth: int = 0) -> Any:
            if isinstance(value, str):
                return value[:200]
            if isinstance(value, list):
                return [compact(item, depth + 1) for item in value[:5]]
            if isinstance(value, dict) and depth < 3:
                return {
                    str(key): compact(item, depth + 1)
                    for key, item in list(value.items())[:20]
                }
            if value is None or isinstance(value, (bool, int, float)):
                return value
            return str(value)[:500]

        bounded = compact(context)
        serialized = json.dumps(bounded, ensure_ascii=False, separators=(",", ":"))
        if len(serialized) <= MAX_CONTEXT_CHARS:
            return bounded
        compact_context: dict[str, Any] = {}
        for key in (
            "intent",
            "confidence",
            "kev_prediction",
            "kev_confidence",
            "kev_is_advisory_only",
            "current_datetime",
            "current_balance",
            "monthly_income",
            "monthly_expense",
        ):
            if key in bounded:
                compact_context[key] = bounded[key]
        explicit_slots = bounded.get("explicit_user_slots")
        if isinstance(explicit_slots, dict):
            compact_context["explicit_user_slots"] = {
                str(key)[:40]: str(value)[:120]
                for key, value in list(explicit_slots.items())[:8]
            }
        slots = bounded.get("slots")
        if isinstance(slots, dict):
            compact_context["slots"] = {
                str(key)[:40]: str(value)[:120]
                for key, value in list(slots.items())[:8]
            }
        return compact_context

    @staticmethod
    def _empty_extraction(domain: str, reason: str) -> dict[str, Any]:
        fields = (
            {"action": "unknown", "type": None, "amount": None, "category": None, "note": None, "date": None}
            if domain == "finance"
            else {"action": "unknown", "title": None, "deadline": None, "priority": None}
        )
        return {**fields, "needs_clarification": True, "extraction_error": reason}

    @classmethod
    def _validate_extraction(
        cls,
        value: Any,
        domain: str,
        fallback: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(value, dict):
            return fallback

        result = dict(fallback)
        actions = {"add", "query", "delete"} if domain == "finance" else {"create", "update", "query"}
        action = value.get("action")
        if action not in actions:
            return fallback
        result["action"] = action
        if domain == "finance":
            result["type"] = value.get("type") if value.get("type") in {"income", "expense"} else None
            amount = value.get("amount")
            if isinstance(amount, str) and amount.isdigit():
                amount = int(amount)
            result["amount"] = amount if isinstance(amount, int) and not isinstance(amount, bool) and amount > 0 else None
            result["category"] = value.get("category") if isinstance(value.get("category"), str) else None
            result["note"] = value.get("note") if isinstance(value.get("note"), str) else None
            date_value = value.get("date")
            result["date"] = cls._validated_iso_datetime(date_value)
            required_missing = action == "add" and (
                result["type"] is None
                or result["amount"] is None
                or not (result["category"] or result["note"])
            )
        else:
            title = value.get("title")
            result["title"] = title[:200] if isinstance(title, str) and title.strip() else None
            result["deadline"] = cls._validated_iso_datetime(value.get("deadline"))
            priority = value.get("priority")
            result["priority"] = priority if priority in {"low", "medium", "high"} else None
            required_missing = action in {"create", "update"} and not result["title"]
        result["needs_clarification"] = required_missing
        result.pop("extraction_error", None)
        return result

    @staticmethod
    def _validated_iso_datetime(value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
        except ValueError:
            try:
                return datetime.combine(date.fromisoformat(value), datetime.min.time()).isoformat()
            except ValueError:
                return None

    def _generate_unavailable_response(self, context: dict[str, Any] | None) -> str:
        """Report unavailable inference without inventing user data."""
        if context:
            return (
                "⚠️ Ollama hiện không khả dụng nên chưa thể tạo phân tích tài chính/công việc "
                "bằng LLM. Dữ liệu thật đã được giữ nguyên; hãy khởi động Ollama rồi thử lại."
            )
        return (
            "⚠️ Ollama hiện không khả dụng nên chưa thể tạo phản hồi phân tích tài chính. "
            "Hãy khởi động Ollama rồi thử lại."
        )


# Singleton instance
ollama_client = OllamaClient()
