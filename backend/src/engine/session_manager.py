"""Redis-backed multi-turn slot state and short-lived chat context."""

import json
from datetime import datetime
from typing import Any
from urllib.parse import quote

from redis import Redis

from src.engine.slot_validator import SlotValidator
from src.schemas.base import ActionResponse, ExecutionStatus, SessionContext

DEFAULT_SESSION_TTL_SECONDS = 1800
MAX_CONTEXT_MESSAGES = 6


class SessionManager:
    """Store pending slots and recent chat context in Redis when configured."""

    def __init__(
        self,
        redis_client: Redis | None = None,
        *,
        ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS,
    ) -> None:
        if ttl_seconds <= 0:
            raise ValueError("Session TTL must be positive.")
        self._redis = redis_client
        self._ttl_seconds = ttl_seconds
        self._sessions: dict[tuple[str, str], SessionContext] = {}
        self._messages: dict[tuple[str, str], list[dict[str, str]]] = {}

    def get_session(self, session_id: str, user_id: str = "default_user") -> SessionContext:
        if self._redis is not None:
            value = self._redis.get(self._slot_key(session_id, user_id))
            if value is not None:
                return SessionContext.model_validate_json(self._decode(value))
            return self._new_session(session_id, user_id)

        key = (user_id, session_id)
        if key not in self._sessions:
            self._sessions[key] = self._new_session(session_id, user_id)
        return self._sessions[key]

    def get_history(
        self,
        session_id: str,
        user_id: str = "default_user",
    ) -> list[dict[str, str]]:
        if self._redis is not None:
            values = self._redis.lrange(self._context_key(session_id, user_id), 0, -1)
            history = [json.loads(self._decode(value)) for value in values]
        else:
            history = self._messages.get((user_id, session_id), [])
        return [dict(message) for message in history[-MAX_CONTEXT_MESSAGES:]]

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        user_id: str = "default_user",
    ) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("Chat context role must be 'user' or 'assistant'.")
        message = json.dumps(
            {"role": role, "content": content[:2000]},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if self._redis is not None:
            key = self._context_key(session_id, user_id)
            pipeline = self._redis.pipeline(transaction=True)
            pipeline.rpush(key, message)
            pipeline.ltrim(key, -MAX_CONTEXT_MESSAGES, -1)
            pipeline.expire(key, self._ttl_seconds)
            pipeline.execute()
            return

        key = (user_id, session_id)
        history = self._messages.setdefault(key, [])
        history.append(json.loads(message))
        del history[:-MAX_CONTEXT_MESSAGES]

    def clear_session(self, session_id: str, user_id: str = "default_user") -> None:
        if self._redis is not None:
            self._redis.delete(
                self._slot_key(session_id, user_id),
                self._context_key(session_id, user_id),
            )
            return

        key = (user_id, session_id)
        self._sessions.pop(key, None)
        self._messages.pop(key, None)

    def save_pending_intent(
        self,
        session_id: str,
        user_id: str,
        intent: str,
        slots: dict[str, Any],
        missing_slot: str,
    ) -> None:
        """Persist a handler-level clarification so the next turn can complete it."""
        session = self.get_session(session_id, user_id)
        session.current_intent = intent
        session.accumulated_slots = dict(slots)
        session.waiting_for_slot = missing_slot
        session.last_updated = datetime.now()
        self._save_pending_session(session)

    def process_turn(
        self,
        session_id: str,
        user_id: str = "default_user",
        intent: str | None = None,
        slots: dict[str, Any] | None = None,
    ) -> ActionResponse:
        """Validate one turn, atomically merging Redis-backed pending slots."""
        if self._redis is None:
            return self._process_turn(session_id, user_id, intent, slots)

        lock_key = f"{self._slot_key(session_id, user_id)}:lock"
        with self._redis.lock(lock_key, timeout=10, blocking_timeout=5):
            return self._process_turn(session_id, user_id, intent, slots)

    def _process_turn(
        self,
        session_id: str,
        user_id: str,
        intent: str | None,
        slots: dict[str, Any] | None,
    ) -> ActionResponse:
        session = self.get_session(session_id, user_id)
        new_slots = dict(slots or {})

        if session.waiting_for_slot and (intent is None or intent == session.current_intent):
            active_intent = session.current_intent
            if active_intent is None:
                return ActionResponse(
                    status=ExecutionStatus.FAILED,
                    domain=_get_domain_fallback(active_intent),
                    intent="unknown",
                    message="Không thể tiếp tục làm rõ vì session thiếu intent đang chờ.",
                )
            merged_slots = dict(session.accumulated_slots)
            merged_slots.update(new_slots)
        else:
            active_intent = intent or session.current_intent
            if not active_intent:
                return ActionResponse(
                    status=ExecutionStatus.FAILED,
                    domain=_get_domain_fallback(active_intent),
                    intent="unknown",
                    message="Không thể xác định intent cho lượt hội thoại.",
                )
            merged_slots = new_slots

        response = SlotValidator.validate(active_intent, merged_slots)
        session.last_updated = datetime.now()

        if response.status == ExecutionStatus.NEED_CLARIFICATION:
            session.current_intent = active_intent
            session.accumulated_slots = merged_slots
            session.waiting_for_slot = response.clarification.missing_slot if response.clarification else None
            self._save_pending_session(session)
        else:
            session.waiting_for_slot = None
            session.accumulated_slots.clear()
            session.current_intent = None
            self._clear_pending_session(session_id, user_id)

        return response

    def _save_pending_session(self, session: SessionContext) -> None:
        if self._redis is not None:
            self._redis.set(
                self._slot_key(session.session_id, session.user_id),
                session.model_dump_json(),
                ex=self._ttl_seconds,
            )
            return
        self._sessions[(session.user_id, session.session_id)] = session

    def _clear_pending_session(self, session_id: str, user_id: str) -> None:
        if self._redis is not None:
            self._redis.delete(self._slot_key(session_id, user_id))

    @staticmethod
    def _new_session(session_id: str, user_id: str) -> SessionContext:
        return SessionContext(session_id=session_id, user_id=user_id)

    @staticmethod
    def _slot_key(session_id: str, user_id: str) -> str:
        return f"slot_filling_state:{quote(user_id, safe='')}:{quote(session_id, safe='')}"

    @staticmethod
    def _context_key(session_id: str, user_id: str) -> str:
        return f"chat_context:{quote(user_id, safe='')}:{quote(session_id, safe='')}"

    @staticmethod
    def _decode(value: bytes | str) -> str:
        return value.decode("utf-8") if isinstance(value, bytes) else value


# Backwards compatibility alias
ContextManager = SessionManager


def _get_domain_fallback(intent: str | None) -> Any:
    from src.schemas.base import DomainType

    if intent and intent.startswith("finance."):
        return DomainType.FINANCE
    if intent and intent.startswith("task."):
        return DomainType.TASK
    return DomainType.SYSTEM
