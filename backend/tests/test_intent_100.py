"""Taxonomy and runtime checks for the 100-intent expansion."""
import json
from pathlib import Path

from src.engine.intent_100 import NEW_100_INTENTS, execute_intent_100


def test_100_intent_corpus_has_grouped_holdouts():
    root = Path(__file__).resolve().parents[1] / "data" / "intent_100"
    rows = {
        part: [json.loads(line) for line in (root / f"kev_{part}.jsonl").read_text(encoding="utf-8").splitlines()]
        for part in ("train", "val", "test")
    }
    labels = [{item["target"]["intent"] for item in items} for items in rows.values()]
    assert labels[0] == labels[1] == labels[2]
    assert len(labels[0]) == 100
    assert NEW_100_INTENTS <= labels[0]
    keys = [{" ".join(item["input"].casefold().split()) for item in items} for items in rows.values()]
    assert not keys[0] & keys[1]
    assert not keys[0] & keys[2]
    assert not keys[1] & keys[2]


class ReadOnlyStorage:
    def list_transactions(self, user_id):
        return []

    def list_tasks(self, user_id, *, status="pending"):
        return []

    def list_records(self, collection, user_id):
        return []


def test_each_new_intent_returns_an_honest_result_without_writing():
    storage = ReadOnlyStorage()
    for intent in NEW_100_INTENTS:
        reply, data, chips = execute_intent_100(intent, {}, "u1", storage)
        assert reply
        assert isinstance(chips, list)
        assert data is None or isinstance(data, dict)
        if data and data.get("implemented") is False:
            assert "chưa" in reply.casefold()
