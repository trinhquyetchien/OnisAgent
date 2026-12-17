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


def test_savings_contribution_and_deletion_keep_balance_in_sync(store):
    goal = store.add_record("savings_goals", "user-a", {
        "title": "Trip", "current_amount": "0",
    })
    added = store.record_savings_contribution("user-a", goal["id"], Decimal("100"))
    withdrawn = store.record_savings_contribution("user-a", goal["id"], Decimal("-30"))
    assert withdrawn["goal"]["current_amount"] == "70"
    assert len(store.list_records("savings_contributions", "user-a")) == 2

    with pytest.raises(ValueError, match="số dư quỹ"):
        store.approve_and_execute("user-a", "delete-contribution", "savings_contribution_delete", {
            "record_id": added["contribution"]["id"],
        })
    assert store.get_record("savings_goals", "user-a", goal["id"])["current_amount"] == "70"
    assert store.get_record("savings_contributions", "user-a", added["contribution"]["id"]) is not None

    store.delete_record("savings_contributions", "user-a", withdrawn["contribution"]["id"])
    assert store.get_record("savings_goals", "user-a", goal["id"])["current_amount"] == "100"
    store.approve_and_execute("user-a", "delete-contribution-2", "savings_contribution_delete", {
        "record_id": added["contribution"]["id"],
    })
    assert store.get_record("savings_goals", "user-a", goal["id"])["current_amount"] == "0"


def test_savings_contribution_rolls_back_balance_when_history_write_fails(store, monkeypatch):
    goal = store.add_record("savings_goals", "user-a", {
        "title": "Trip", "current_amount": "0",
    })
    original_record = DomainStorage._record

    def fail_on_contribution(row):
        if row.collection == "savings_contributions":
            raise RuntimeError("history unavailable")
        return original_record(row)

    monkeypatch.setattr(DomainStorage, "_record", staticmethod(fail_on_contribution))
    with pytest.raises(RuntimeError, match="history unavailable"):
        store.record_savings_contribution("user-a", goal["id"], Decimal("100"))
    assert store.get_record("savings_goals", "user-a", goal["id"])["current_amount"] == "0"
    assert store.list_records("savings_contributions", "user-a") == []


def test_deleting_debt_removes_linked_repayments(store):
    debt = store.add_record("debts", "user-a", {"person": "Nam", "amount": "70"})
    repayment = store.add_record("debt_repayments", "user-a", {
        "debt_id": debt["id"], "amount": "30",
    })
    other = store.add_record("debts", "user-b", {"person": "Nam", "amount": "70"})
    other_repayment = store.add_record("debt_repayments", "user-b", {
        "debt_id": other["id"], "amount": "30",
    })

    store.approve_and_execute("user-a", "delete-debt", "debt_delete", {"record_id": debt["id"]})

    assert store.get_record("debts", "user-a", debt["id"]) is None
    assert store.get_record("debt_repayments", "user-a", repayment["id"]) is None
    assert store.get_record("debt_repayments", "user-b", other_repayment["id"]) is not None
