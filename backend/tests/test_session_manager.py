"""Unit tests for multi-turn session context and slot merging."""

from decimal import Decimal
import pytest

from src.config import load_settings
from src.engine.session_manager import SessionManager
from src.schemas.base import ExecutionStatus


class FakePipeline:
    def __init__(self, redis_client):
        self.redis_client = redis_client
        self.commands = []

    def rpush(self, key, value):
        self.commands.append(("rpush", key, value))
        return self

    def ltrim(self, key, start, end):
        self.commands.append(("ltrim", key, start, end))
        return self

    def expire(self, key, ttl):
        self.commands.append(("expire", key, ttl))
        return self

    def execute(self):
        for command in self.commands:
            getattr(self.redis_client, command[0])(*command[1:])


class FakeLock:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.lists = {}
        self.ttls = {}

    def get(self, key):
        return self.values.get(key)

    def set(self, key, value, ex=None):
        self.values[key] = value
        self.ttls[key] = ex

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)
            self.lists.pop(key, None)
            self.ttls.pop(key, None)

    def rpush(self, key, value):
        self.lists.setdefault(key, []).append(value)

    def ltrim(self, key, start, end):
        values = self.lists.get(key, [])
        start = start if start >= 0 else max(0, len(values) + start)
        end = end if end >= 0 else len(values) + end
        self.lists[key] = values[start : end + 1]

    def lrange(self, key, start, end):
        values = self.lists.get(key, [])
        end = len(values) if end == -1 else end + 1
        return values[start:end]

    def expire(self, key, ttl):
        self.ttls[key] = ttl

    def pipeline(self, transaction=True):
        return FakePipeline(self)

    def lock(self, key, timeout, blocking_timeout):
        return FakeLock()


def test_redis_session_ttl_must_be_positive(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "csv")
    monkeypatch.setenv("REDIS_SESSION_TTL_SECONDS", "0")

    with pytest.raises(ValueError, match="must be positive"):
        load_settings()


def test_multiturn_clarification_merge_amount():
    manager = SessionManager()
    session_id = "test_session_1"

    # Turn 1: User says "Vừa mua trà sữa" -> Missing amount
    turn1_res = manager.process_turn(
        session_id=session_id,
        intent="finance.expense.create",
        slots={"note": "trà sữa", "category": "đồ uống"},
    )

    assert turn1_res.status == ExecutionStatus.NEED_CLARIFICATION
    assert turn1_res.clarification.missing_slot == "amount"

    # Turn 2: User supplements amount "45000"
    turn2_res = manager.process_turn(
        session_id=session_id,
        slots={"amount": 45000},
    )

    assert turn2_res.status == ExecutionStatus.READY
    assert turn2_res.slots["amount"] == Decimal("45000")
    assert turn2_res.slots["note"] == "trà sữa"
    assert turn2_res.slots["category"] == "đồ uống"
    assert turn2_res.slots["account"] == "default_account"


def test_multiturn_task_clarification_merge():
    manager = SessionManager()
    session_id = "test_session_2"

    # Turn 1: Task create without title
    turn1_res = manager.process_turn(
        session_id=session_id,
        intent="task.create",
        slots={},
    )
    assert turn1_res.status == ExecutionStatus.NEED_CLARIFICATION
    assert turn1_res.clarification.missing_slot == "title"

    # Turn 2: User provides title
    turn2_res = manager.process_turn(
        session_id=session_id,
        slots={"title": "Họp nhóm OnisAgent"},
    )
    assert turn2_res.status == ExecutionStatus.READY
    assert turn2_res.slots["title"] == "Họp nhóm OnisAgent"
    assert turn2_res.slots["category"] == "Chung"


def test_multiturn_intent_switch_clears_previous_slots():
    manager = SessionManager()
    session_id = "test_session_3"

    # Turn 1: Expense missing amount
    manager.process_turn(
        session_id=session_id,
        intent="finance.expense.create",
        slots={"note": "cà phê"},
    )

    # Turn 2: User decides to switch intent to check balance
    turn2_res = manager.process_turn(
        session_id=session_id,
        intent="finance.balance.query",
        slots={},
    )
    assert turn2_res.status == ExecutionStatus.READY
    assert turn2_res.slots["account"] == "all"


def test_redis_slot_state_survives_manager_recreation_and_is_user_scoped():
    redis_client = FakeRedis()
    first_manager = SessionManager(redis_client, ttl_seconds=60)

    response = first_manager.process_turn(
        session_id="shared-thread",
        user_id="user-a",
        intent="finance.add_expense",
        slots={"note": "cà phê"},
    )

    assert response.status == ExecutionStatus.NEED_CLARIFICATION
    state_key = "slot_filling_state:user-a:shared-thread"
    assert redis_client.ttls[state_key] == 60

    second_manager = SessionManager(redis_client, ttl_seconds=60)
    resumed = second_manager.get_session("shared-thread", "user-a")
    isolated = second_manager.get_session("shared-thread", "user-b")

    assert resumed.waiting_for_slot == "amount"
    assert resumed.accumulated_slots == {"note": "cà phê"}
    assert isolated.waiting_for_slot is None

    completed = second_manager.process_turn(
        session_id="shared-thread",
        user_id="user-a",
        slots={"amount": 45000},
    )

    assert completed.status == ExecutionStatus.READY
    assert state_key not in redis_client.values


def test_redis_chat_context_keeps_six_recent_messages_and_refreshes_ttl():
    redis_client = FakeRedis()
    manager = SessionManager(redis_client, ttl_seconds=1800)

    for index in range(8):
        manager.append_message("thread", "user", f"message {index}", "user-a")

    history = manager.get_history("thread", "user-a")

    assert [message["content"] for message in history] == [
        "message 2",
        "message 3",
        "message 4",
        "message 5",
        "message 6",
        "message 7",
    ]
    assert redis_client.ttls["chat_context:user-a:thread"] == 1800
