"""Regressions for finance requests that previously returned unrelated records."""

import json

import httpx

from src.agents.ollama_client import OllamaClient
import src.main as main


def test_transaction_history_drops_ungrounded_llm_filters(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": json.dumps({"slots": {
                "category": "finance",
                "keyword": "history",
                "time_range": "current",
            }})}}

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def post(self, *_args, **_kwargs):
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    client = OllamaClient(base_url="http://ollama.test", model="test")
    slots = client.extract_intent_slots(
        "liệt kê lịch sử giao dịch của tôi", "finance.query_transactions",
    )
    assert slots == {}


def test_balance_plan_with_sparse_history_asks_before_saving(monkeypatch):
    class FakeStorage:
        def summary(self, _user_id):
            return {"balance": 14935000}

        def list_transactions(self, _user_id):
            return [{"type": "expense", "category": "Tiết kiệm", "amount": "100000"}]

        def list_records(self, _collection, _user_id):
            return []

        def add_record(self, *_args):
            raise AssertionError("A suggestion must not be saved")

    monkeypatch.setattr(main, "storage", FakeStorage())
    reply, data, _ = main.execute_fast_path_action("finance.budget_plan", {}, "user")
    assert "14.935.000" in reply
    assert data["needs_clarification"] is True
    assert data["saved"] is False
