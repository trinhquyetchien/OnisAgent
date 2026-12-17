"""PostgreSQL repository for the finance and task API."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.database import postgres
from src.models.domain_models import DomainRecord, HitlApproval, Task, Transaction


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (datetime,)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


class DomainStorage:
    """Keep the API's existing response shapes while persisting in SQL."""

    @staticmethod
    def _money(value: Any) -> str:
        amount = Decimal(str(value))
        rendered = format(amount, "f")
        return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered

    @staticmethod
    def _transaction(row: Transaction) -> dict[str, Any]:
        result = {
            "id": row.id, "user_id": row.user_id, "amount": DomainStorage._money(row.amount),
            "type": row.type, "description": row.description, "category": row.category,
            "account": row.account, "created_at": row.created_at.isoformat(),
        }
        if row.updated_at:
            result["updated_at"] = row.updated_at.isoformat()
        return result

    @staticmethod
    def _task(row: Task) -> dict[str, Any]:
        result = {
            "id": row.id, "user_id": row.user_id, "status": row.status,
            "created_at": row.created_at.isoformat(), "title": row.title,
            **row.values,
        }
        if row.updated_at:
            result["updated_at"] = row.updated_at.isoformat()
        return result

    @staticmethod
    def _record(row: DomainRecord) -> dict[str, Any]:
        result = {
            "id": row.id, "user_id": row.user_id,
            "created_at": row.created_at.isoformat(), **row.values,
        }
        if row.updated_at:
            result["updated_at"] = row.updated_at.isoformat()
        return result

    def add_transaction(self, user_id: str, *, amount: Any, transaction_type: str,
                        description: str, category: str = "Khác", account: str = "default_account") -> dict[str, Any]:
        with postgres.SessionLocal.begin() as db:
            row = Transaction(id=f"tx_{uuid4().hex[:12]}", user_id=user_id,
                              amount=Decimal(str(amount)), type=transaction_type,
                              description=description, category=category, account=account,
                              created_at=_now())
            db.add(row)
            db.flush()
            return self._transaction(row)

    def list_transactions(self, user_id: str, *, category: str | None = None,
                          keyword: str | None = None) -> list[dict[str, Any]]:
        with postgres.SessionLocal() as db:
            rows = db.scalars(select(Transaction).where(Transaction.user_id == user_id).order_by(Transaction.created_at)).all()
            result = [self._transaction(row) for row in rows]
        if category and category.lower() not in {"all", "tất cả"}:
            result = [row for row in result if category.casefold() in row["category"].casefold()]
        if keyword and keyword not in {"all", "tất cả"}:
            result = [row for row in result if keyword.casefold() in json.dumps(row, ensure_ascii=False).casefold()]
        return result

    def get_transaction(self, user_id: str, transaction_id: str) -> dict[str, Any] | None:
        with postgres.SessionLocal() as db:
            row = db.scalar(select(Transaction).where(Transaction.user_id == user_id, Transaction.id == transaction_id))
            return self._transaction(row) if row else None

    def update_transaction(self, user_id: str, transaction_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        with postgres.SessionLocal.begin() as db:
            row = db.scalar(select(Transaction).where(Transaction.user_id == user_id, Transaction.id == transaction_id))
            if row is None:
                return None
            for key in ("amount", "type", "description", "category", "account"):
                if key in values and values[key] is not None:
                    setattr(row, key, Decimal(str(values[key])) if key == "amount" else values[key])
            row.updated_at = _now()
            db.flush()
            return self._transaction(row)

    def delete_transaction(self, user_id: str, transaction_id: str) -> dict[str, Any] | None:
        with postgres.SessionLocal.begin() as db:
            row = db.scalar(select(Transaction).where(Transaction.user_id == user_id, Transaction.id == transaction_id))
            if row is None:
                return None
            result = self._transaction(row)
            db.delete(row)
            return result

    def summary(self, user_id: str) -> dict[str, Decimal]:
        rows = self.list_transactions(user_id)
        income = sum((Decimal(row["amount"]) for row in rows if row["type"] == "income"), Decimal(0))
        expense = sum((Decimal(row["amount"]) for row in rows if row["type"] == "expense"), Decimal(0))
        return {"income": income, "expense": expense, "balance": income - expense}

    def add_task(self, user_id: str, slots: dict[str, Any]) -> dict[str, Any]:
        clean = _jsonable(slots)
        with postgres.SessionLocal.begin() as db:
            row = Task(id=f"task_{uuid4().hex[:12]}", user_id=user_id,
                       status="pending", title=str(clean.pop("title")), values=clean,
                       created_at=_now())
            db.add(row)
            db.flush()
            return self._task(row)

    def list_tasks(self, user_id: str, *, status: str | None = "pending",
                   keyword: str | None = None) -> list[dict[str, Any]]:
        with postgres.SessionLocal() as db:
            query = select(Task).where(Task.user_id == user_id).order_by(Task.created_at)
            if status and status != "all":
                query = query.where(Task.status == status)
            result = [self._task(row) for row in db.scalars(query)]
        if keyword:
            result = [row for row in result if keyword.casefold() in json.dumps(row, ensure_ascii=False).casefold()]
        return result

    def _find_task(self, db: Any, user_id: str, slots: dict[str, Any]) -> Task | None:
        if slots.get("task_id"):
            return db.scalar(select(Task).where(Task.user_id == user_id, Task.id == slots["task_id"]))
        title = slots.get("title")
        if title:
            rows = db.scalars(select(Task).where(Task.user_id == user_id)).all()
            return next((row for row in rows if str(title).casefold() in row.title.casefold()), None)
        return None

    def update_task(self, user_id: str, slots: dict[str, Any], status: str | None) -> dict[str, Any] | None:
        with postgres.SessionLocal.begin() as db:
            row = self._find_task(db, user_id, slots)
            if row is None:
                return None
            if status is not None:
                row.status = status
            changes = {key: value for key, value in slots.items() if key not in {"task_id", "id", "user_id", "status", "title"}}
            if changes:
                row.values = {**row.values, **_jsonable(changes)}
            if "title" in slots and slots.get("task_id"):
                row.title = str(slots["title"])
            row.updated_at = _now()
            db.flush()
            return self._task(row)

    def delete_task(self, user_id: str, slots: dict[str, Any]) -> dict[str, Any] | None:
        with postgres.SessionLocal.begin() as db:
            row = self._find_task(db, user_id, slots)
            if row is None:
                return None
            result = self._task(row)
            db.delete(row)
            return result

    def add_record(self, collection: str, user_id: str, values: dict[str, Any]) -> dict[str, Any]:
        with postgres.SessionLocal.begin() as db:
            row = DomainRecord(id=f"{collection}_{uuid4().hex[:12]}", user_id=user_id,
                               collection=collection, values=_jsonable(values), created_at=_now())
            db.add(row)
            db.flush()
            return self._record(row)

    def list_records(self, collection: str, user_id: str) -> list[dict[str, Any]]:
        with postgres.SessionLocal() as db:
            rows = db.scalars(select(DomainRecord).where(DomainRecord.collection == collection,
                                                         DomainRecord.user_id == user_id).order_by(DomainRecord.created_at)).all()
            return [self._record(row) for row in rows]

    def get_record(self, collection: str, user_id: str, record_id: str) -> dict[str, Any] | None:
        with postgres.SessionLocal() as db:
            row = db.scalar(select(DomainRecord).where(DomainRecord.collection == collection,
                                                       DomainRecord.user_id == user_id, DomainRecord.id == record_id))
            return self._record(row) if row else None

    def update_record(self, collection: str, user_id: str, record_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        with postgres.SessionLocal.begin() as db:
            row = db.scalar(select(DomainRecord).where(DomainRecord.collection == collection,
                                                       DomainRecord.user_id == user_id, DomainRecord.id == record_id))
            if row is None:
                return None
            row.values = {**row.values, **_jsonable({key: value for key, value in values.items() if value is not None})}
            row.updated_at = _now()
            db.flush()
            return self._record(row)

    def delete_record(self, collection: str, user_id: str, record_id: str) -> dict[str, Any] | None:
        with postgres.SessionLocal.begin() as db:
            row = db.scalar(select(DomainRecord).where(DomainRecord.collection == collection,
                                                       DomainRecord.user_id == user_id, DomainRecord.id == record_id))
            if row is None:
                return None
            result = self._record(row)
            if collection in {"debts", "savings_goals"}:
                self._delete_child_records(db, user_id, row)
            elif collection == "savings_contributions":
                self._reverse_savings_contribution(db, user_id, row)
            elif collection == "debt_repayments":
                self._reverse_debt_repayment(db, user_id, row)
            db.delete(row)
            return result

    @staticmethod
    def _delete_child_records(db: Any, user_id: str, parent: DomainRecord) -> None:
        child_collection, parent_key = {
            "debts": ("debt_repayments", "debt_id"),
            "savings_goals": ("savings_contributions", "goal_id"),
        }[parent.collection]
        children = db.scalars(select(DomainRecord).where(
            DomainRecord.user_id == user_id,
            DomainRecord.collection == child_collection,
        )).all()
        for child in children:
            if child.values.get(parent_key) == parent.id:
                db.delete(child)

    @staticmethod
    def _reverse_savings_contribution(db: Any, user_id: str, contribution: DomainRecord) -> None:
        goal = db.scalar(select(DomainRecord).where(
            DomainRecord.user_id == user_id,
            DomainRecord.collection == "savings_goals",
            DomainRecord.id == contribution.values.get("goal_id"),
        ).with_for_update())
        if goal is None:
            raise ValueError("Mục tiêu tiết kiệm gốc không còn tồn tại.")
        contribution_amount = Decimal(str(contribution.values.get("amount", "0")))
        current_amount = Decimal(str(goal.values.get("current_amount", "0")))
        new_amount = current_amount - contribution_amount
        if (not contribution_amount.is_finite() or not current_amount.is_finite()
                or new_amount < 0):
            raise ValueError("Không thể xóa khoản góp vì số dư quỹ sẽ không hợp lệ.")
        goal.values = _jsonable({**goal.values, "current_amount": str(new_amount)})
        goal.updated_at = _now()

    @staticmethod
    def _reverse_debt_repayment(db: Any, user_id: str, repayment: DomainRecord) -> None:
        debt = db.scalar(select(DomainRecord).where(
            DomainRecord.user_id == user_id,
            DomainRecord.collection == "debts",
            DomainRecord.id == repayment.values.get("debt_id"),
        ).with_for_update())
        if debt is None:
            raise ValueError("Khoản nợ gốc không còn tồn tại.")
        repayment_amount = Decimal(str(repayment.values.get("amount", "0")))
        original_amount = Decimal(str(debt.values.get("original_amount", "0")))
        current_amount = Decimal(str(
            debt.values.get("remaining_amount", debt.values.get("amount", "0"))
        ))
        restored_amount = current_amount + repayment_amount
        if (not repayment_amount.is_finite() or repayment_amount <= 0
                or not original_amount.is_finite() or not current_amount.is_finite()
                or restored_amount > original_amount):
            raise ValueError("Lịch sử trả nợ không khớp với số dư nợ hiện tại.")
        debt.values = _jsonable({
            **debt.values,
            "amount": str(restored_amount),
            "remaining_amount": str(restored_amount),
            "status": "open" if restored_amount == original_amount else "partial",
        })
        debt.updated_at = _now()

    def record_savings_contribution(
        self, user_id: str, goal_id: str, amount: Decimal
    ) -> dict[str, Any] | None:
        """Update a savings balance and its history in one transaction."""
        if not amount.is_finite() or amount == 0:
            raise ValueError("Số tiền đóng góp không hợp lệ.")
        with postgres.SessionLocal.begin() as db:
            goal = db.scalar(select(DomainRecord).where(
                DomainRecord.user_id == user_id,
                DomainRecord.collection == "savings_goals",
                DomainRecord.id == goal_id,
            ).with_for_update())
            if goal is None:
                return None
            current = Decimal(str(goal.values.get("current_amount", "0")))
            new_amount = current + amount
            if not current.is_finite() or new_amount < 0:
                return {"error": "insufficient_balance", "current_amount": str(current)}
            goal.values = _jsonable({**goal.values, "current_amount": str(new_amount)})
            goal.updated_at = _now()
            contribution = DomainRecord(
                id=f"savings_contributions_{uuid4().hex[:12]}",
                user_id=user_id,
                collection="savings_contributions",
                values=_jsonable({
                    "goal_id": goal.id,
                    "goal_name": goal.values.get("title", goal.values.get("goal_name")),
                    "amount": amount,
                }),
                created_at=_now(),
            )
            db.add(contribution)
            db.flush()
            return {"goal": self._record(goal), "contribution": self._record(contribution)}

    def repay_debt(
        self,
        user_id: str,
        person: str,
        debt_type: str,
        amount: Any,
        debt_id: str | None = None,
    ) -> dict[str, Any] | None:
        """Apply a repayment to one matching open debt and persist its receipt atomically."""
        payment_amount = Decimal(str(amount))
        with postgres.SessionLocal.begin() as db:
            transactions = db.scalars(
                select(Transaction).where(Transaction.user_id == user_id).with_for_update()
            ).all()
            balance = sum(
                (row.amount if row.type == "income" else -row.amount
                 for row in transactions if row.type in {"income", "expense"}),
                Decimal(0),
            )
            rows = db.scalars(select(DomainRecord).where(
                DomainRecord.collection == "debts",
                DomainRecord.user_id == user_id,
            )).all()
            matches = [
                row for row in rows
                if (debt_id is None or row.id == debt_id)
                and str(row.values.get("person", "")).casefold() == person.casefold()
                and row.values.get("debt_type") == debt_type
                and row.values.get("status", "open") in {"open", "partial"}
            ]
            if len(matches) != 1:
                return None

            debt = matches[0]
            remaining = Decimal(str(debt.values.get("remaining_amount", debt.values.get("amount", "0"))))
            if payment_amount <= 0 or payment_amount > remaining:
                return {"error": "repayment_exceeds_balance", "remaining_amount": str(remaining)}
            if debt_type == "borrow" and payment_amount > balance:
                return {"error": "insufficient_funds", "balance": str(balance)}

            new_remaining = remaining - payment_amount
            updated_values = {
                **debt.values,
                "original_amount": debt.values.get("original_amount", str(remaining)),
                "amount": str(new_remaining),
                "remaining_amount": str(new_remaining),
                "status": "repaid" if new_remaining == 0 else "partial",
            }
            debt.values = _jsonable(updated_values)
            debt.updated_at = _now()
            repayment = DomainRecord(
                id=f"debt_repayments_{uuid4().hex[:12]}",
                user_id=user_id,
                collection="debt_repayments",
                values=_jsonable({
                    "debt_id": debt.id,
                    "person": person,
                    "debt_type": debt_type,
                    "amount": payment_amount,
                    "remaining_amount": new_remaining,
                    "transaction_type": "expense" if debt_type == "borrow" else "income",
                }),
                created_at=_now(),
            )
            transaction_type = "expense" if debt_type == "borrow" else "income"
            transaction = Transaction(
                id=f"tx_{uuid4().hex[:12]}", user_id=user_id,
                amount=payment_amount, type=transaction_type,
                description=(f"Trả nợ cho {person}" if debt_type == "borrow"
                             else f"Thu hồi nợ từ {person}"),
                category="Trả nợ" if debt_type == "borrow" else "Thu hồi nợ",
                account="default_account", created_at=_now(),
            )
            db.add(repayment)
            db.add(transaction)
            db.flush()
            return {
                "debt": self._record(debt), "repayment": self._record(repayment),
                "transaction": self._transaction(transaction),
                "balance": str(balance - payment_amount if debt_type == "borrow" else balance + payment_amount),
            }

    def get_approval(self, user_id: str, idempotency_key: str) -> dict[str, Any] | None:
        with postgres.SessionLocal() as db:
            row = db.scalar(select(HitlApproval).where(
                HitlApproval.user_id == user_id,
                HitlApproval.idempotency_key == idempotency_key,
            ))
            return self._approval(row) if row else None

    def add_correction(self, user_id: str, values: dict[str, Any]) -> dict[str, Any]:
        return self.add_record("correction_history", user_id, values)

    def list_corrections(self, user_id: str) -> list[dict[str, Any]]:
        return self.list_records("correction_history", user_id)

    def approve_and_execute(self, user_id: str, idempotency_key: str,
                            action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Commit an approval and its side effect in one database transaction."""
        try:
            with postgres.SessionLocal.begin() as db:
                existing = db.scalar(select(HitlApproval).where(
                    HitlApproval.user_id == user_id,
                    HitlApproval.idempotency_key == idempotency_key,
                ))
                if existing is not None:
                    return self._approval(existing)
                approval = HitlApproval(id=f"hitl_{uuid4().hex[:12]}", user_id=user_id,
                                        idempotency_key=idempotency_key,
                                        action={"action": action, "payload": _jsonable(payload)},
                                        approved_at=_now())
                db.add(approval)
                db.flush()

                if action == "task_delete":
                    task = self._find_task(db, user_id, payload)
                    if task is not None:
                        db.delete(task)
                elif action == "event_delete":
                    task = db.scalar(select(Task).where(
                        Task.user_id == user_id,
                        Task.id == payload.get("task_id"),
                    ))
                    if task is not None and task.values.get("is_event") is True:
                        db.delete(task)
                elif action == "transaction_delete":
                    transaction = db.scalar(select(Transaction).where(
                        Transaction.user_id == user_id,
                        Transaction.id == payload.get("transaction_id"),
                    ))
                    if transaction is not None:
                        db.delete(transaction)
                elif action == "debt_repayment_delete":
                    repayment = db.scalar(select(DomainRecord).where(
                        DomainRecord.user_id == user_id,
                        DomainRecord.collection == "debt_repayments",
                        DomainRecord.id == payload.get("record_id"),
                    ))
                    if repayment is not None:
                        self._reverse_debt_repayment(db, user_id, repayment)
                        db.delete(repayment)
                elif action in {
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
                    }[action]
                    record = db.scalar(select(DomainRecord).where(
                        DomainRecord.user_id == user_id,
                        DomainRecord.collection == collection,
                        DomainRecord.id == payload.get("record_id"),
                    ))
                    if record is not None:
                        if action == "savings_contribution_delete":
                            self._reverse_savings_contribution(db, user_id, record)
                        elif action in {"debt_delete", "savings_delete"}:
                            self._delete_child_records(db, user_id, record)
                        db.delete(record)
                elif action in {"savings_create", "loan_apply"}:
                    collection = "savings_goals" if action == "savings_create" else "plans"
                    values = (
                        {
                            **payload,
                            "title": payload.get("title") or payload.get("goal_name"),
                            "status": "active",
                        }
                        if action == "savings_create"
                        else {**payload, "status": "approved"}
                    )
                    db.add(DomainRecord(id=f"{collection}_{uuid4().hex[:12]}",
                                        user_id=user_id, collection=collection,
                                        values=_jsonable(values), created_at=_now()))
                elif action == "transfer":
                    db.add(Transaction(id=f"tx_{uuid4().hex[:12]}", user_id=user_id,
                                       amount=Decimal(str(payload["amount"])), type="transfer",
                                       description=f"Chuyển từ {payload['from_account']} sang {payload['to_account']}",
                                       category="Chuyển khoản", account=payload["to_account"],
                                       created_at=_now()))
                db.flush()
                return self._approval(approval)
        except IntegrityError:
            # A concurrent request won the unique idempotency key race.
            with postgres.SessionLocal() as db:
                existing = db.scalar(select(HitlApproval).where(
                    HitlApproval.user_id == user_id,
                    HitlApproval.idempotency_key == idempotency_key,
                ))
                if existing is None:
                    raise
                return self._approval(existing)

    @staticmethod
    def _approval(row: HitlApproval) -> dict[str, Any]:
        approved_at = row.approved_at
        if approved_at.tzinfo is None:
            approved_at = approved_at.replace(tzinfo=timezone.utc)
        return {"id": row.id, "user_id": row.user_id,
                "idempotency_key": row.idempotency_key, "action": row.action,
                "approved_at": approved_at.isoformat()}
