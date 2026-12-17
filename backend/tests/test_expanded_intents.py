"""Exercise read-only answers and the expansion dataset contract."""
import json
from pathlib import Path

from src.engine.expanded_intents import EXPANDED_READ_ONLY_INTENTS, execute_expanded_intent


class FakeStorage:
    def list_transactions(self, user_id):
        return [
            {"type": "income", "amount": "1000000", "category": "Lương"},
            {"type": "expense", "amount": "200000", "category": "Ăn uống"},
        ]

    def summary(self, user_id):
        return {"balance": 800000}

    def list_tasks(self, user_id, *, status="pending"):
        return [
            {"status": "pending", "title": "Báo cáo", "priority": "high", "deadline": "2020-01-01T00:00:00Z"},
            {"status": "completed", "title": "Duyệt báo cáo"},
        ]

    def list_records(self, collection, user_id):
        return []


def test_expanded_intents_are_read_only_and_have_answers():
    storage = FakeStorage()
    for intent in EXPANDED_READ_ONLY_INTENTS:
        reply, data, chips = execute_expanded_intent(intent, {"category": "Ăn uống", "project": "A", "amount": 100000}, "u1", storage)
        assert reply and "chưa có executor" not in reply
        assert isinstance(chips, list)
        assert data is None or isinstance(data, dict)
    reply, data, _ = execute_expanded_intent("finance.query_expense", {}, "u1", storage)
    assert data["total"] == "200000"
    reply, data, _ = execute_expanded_intent("task.query_overdue", {}, "u1", storage)
    assert len(data["tasks"]) == 1


def test_expansion_has_disjoint_utterances_and_all_labels_in_each_split():
    root = Path(__file__).resolve().parents[1] / "data" / "expanded"
    parts = {}
    for part in ("train", "val", "test"):
        rows = [json.loads(line) for line in (root / f"kev_{part}.jsonl").read_text(encoding="utf-8").splitlines()]
        parts[part] = rows
    labels = [{r["target"]["intent"] for r in rows} for rows in parts.values()]
    assert labels[0] == labels[1] == labels[2]
    assert len(labels[0]) >= 59
    keys = [{" ".join(r["input"].casefold().split()) for r in rows} for rows in parts.values()]
    assert not keys[0] & keys[1]
    assert not keys[0] & keys[2]
    assert not keys[1] & keys[2]
