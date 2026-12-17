"""Repository behavior with an isolated relational test database."""

from decimal import Decimal

import pytest

from src.database import postgres
from src.database.domain_storage import DomainStorage
from src.database.postgres import Base, create_database_engine
from src.models import auth_models, domain_models  # noqa: F401


@pytest.fixture
def store(tmp_path, monkeypatch):
    engine = create_database_engine(f"sqlite:///{tmp_path / 'domain-test.db'}")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(postgres, "SessionLocal", postgres.sessionmaker(bind=engine, expire_on_commit=False))
    yield DomainStorage()
    engine.dispose()


def test_transactions_are_isolated_and_keep_decimal_values(store):
    item = store.add_transaction("user-a", amount=Decimal("12500.10"),
                                 transaction_type="expense", description="Coffee")
    assert item["amount"] == "12500.1"
    assert store.summary("user-a")["balance"] == Decimal("-12500.1000")
    assert store.list_transactions("user-b") == []
    assert store.get_transaction("user-b", item["id"]) is None


def test_task_updates_and_approval_are_persisted_once(store):
    task = store.add_task("user-a", {"title": "Submit report", "deadline": "2026-12-17"})
    changed = store.update_task("user-a", {"task_id": task["id"], "deadline": "2026-12-18"}, "pending")
    assert changed["deadline"] == "2026-12-18"

    first = store.approve_and_execute("user-a", "delete-1", "task_delete", {"task_id": task["id"]})
    second = store.approve_and_execute("user-a", "delete-1", "task_delete", {"task_id": task["id"]})
    assert first == second
    assert store.list_tasks("user-a") == []

    store.approve_and_execute("user-a", "transfer-1", "transfer", {
        "amount": "100", "from_account": "A", "to_account": "B",
    })
    store.approve_and_execute("user-a", "transfer-1", "transfer", {
        "amount": "100", "from_account": "A", "to_account": "B",
    })
    assert len(store.list_transactions("user-a")) == 1
