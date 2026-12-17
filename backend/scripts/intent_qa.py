"""Exercise three corpus examples per intent through the chat API."""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.database import postgres
from src.database.postgres import Base, create_database_engine
from src.engine.session_manager import SessionManager
import src.main as main


BACKEND = Path(__file__).resolve().parents[1]
CORPUS = BACKEND / "data/intent_100/kev_test.jsonl"
REPORT = BACKEND / "models/reports/intent_qa_latest.md"


def _seed_user(user_id: str, slots: dict[str, object], intent: str) -> None:
    storage = main.storage
    storage.add_transaction(
        user_id,
        amount=125000,
        transaction_type="expense",
        description=str(slots.get("transaction_name") or slots.get("description") or "Cà phê"),
        category="Ăn uống",
    )
    storage.add_transaction(
        user_id,
        amount=12000000,
        transaction_type="income",
        description="Lương",
        category="Thu nhập",
    )
    if intent == "task.delete":
        title = str(slots.get("title") or slots.get("task_query") or "Nộp báo cáo")
    elif intent in {"task.search", "task.query_by_tag"}:
        title = str(slots.get("keyword") or slots.get("title") or "Nộp báo cáo")
    else:
        title = str(slots.get("task_query") or slots.get("title") or "Nộp báo cáo")
    if not intent.startswith("task.") or intent not in {
        "task.create",
        "task.create_recurring",
        "task.schedule_event",
        "task.plan_schedule",
        "task.record_work_session",
    }:
        storage.add_task(
            user_id,
            {
                "title": title,
                "deadline": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
                "priority": "high",
                "project": "QA",
                "recurrence": "weekly",
                "is_event": intent in {"task.get_event", "task.update_event", "task.delete_event"},
                "start_time": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
            },
        )
    debt = storage.add_record(
        "debts",
        user_id,
        {
            "person": str(slots.get("person") or "Nam"),
            "amount": "500000",
            "debt_type": str(slots.get("debt_type") or "lend"),
            "status": "open",
        },
    )
    storage.add_record(
        "debt_repayments",
        user_id,
        {
            "debt_id": debt["id"],
            "person": debt["person"],
            "debt_type": debt["debt_type"],
            "amount": "50000",
            "remaining_amount": "450000",
        },
    )
    storage.add_record(
        "budgets",
        user_id,
        {"category": "Ăn uống", "limit_amount": "3000000", "spent_amount": "125000"},
    )
    savings_goal = storage.add_record(
        "savings_goals",
        user_id,
        {
            "title": "Quỹ khẩn cấp",
            "target_amount": "5000000",
            "current_amount": "1000000",
            "monthly_contribution": "500000",
        },
    )
    storage.add_record(
        "savings_contributions",
        user_id,
        {
            "goal_id": savings_goal["id"],
            "goal_name": savings_goal["title"],
            "amount": "50000",
        },
    )
    storage.add_record(
        "budget_alerts",
        user_id,
        {"category": "Ăn uống", "threshold_percent": 80, "enabled": True},
    )
    storage.add_record(
        "work_sessions",
        user_id,
        {"title": "Phiên làm việc QA", "duration_minutes": 45},
    )
    storage.add_record(
        "reminders",
        user_id,
        {"title": "Đóng tiền điện", "bill_name": "Tiền điện", "due_date": "2026-12-31"},
    )
    storage.add_record(
        "plans",
        user_id,
        {"title": "Kế hoạch QA", "kind": "expense_task", "budget": "1000000"},
    )
    storage.add_record("user_memories", user_id, {"content": "Ưu tiên tiết kiệm cho quỹ khẩn cấp"})


def _select_cases(client: TestClient) -> dict[str, list[dict[str, Any]]]:
    selected: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        expected = row["target"]["intent"]
        if len(selected[expected]) == 3:
            continue
        response = client.post("/api/v1/intent/classify", json={"text": row["input"]})
        if response.status_code == 200:
            classified = response.json()
            selected[expected].append(
                {
                    "question": row["input"],
                    "classified_intent": classified["intent"],
                    "confidence": classified["confidence"],
                }
            )
    incomplete = {intent: len(questions) for intent, questions in selected.items() if len(questions) != 3}
    if incomplete or len(selected) != 111:
        raise RuntimeError(f"Corpus did not yield three examples per intent: {incomplete}")
    return selected


def _run() -> str:
    main.AUTH_REQUIRED = False
    main.create_redis_session_manager = lambda: (SessionManager(), None)
    if model_path := os.getenv("KEV_MODEL_PATH"):
        main.MODEL_PATH = Path(model_path)
    with TemporaryDirectory(prefix="onis-intent-qa-") as tmp:
        engine = create_database_engine(f"sqlite:///{tmp}/qa.sqlite")
        Base.metadata.create_all(bind=engine)
        postgres.SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
        with TestClient(main.app) as client:
            cases = _select_cases(client)
            results: dict[str, list[tuple[str, str, float, str, str, str, str]]] = {}
            statuses: Counter[str] = Counter()
            routes: Counter[str] = Counter()
            approvals: Counter[str] = Counter()
            matched_labels = 0
            approval_failures: list[str] = []
            approval_actions = {
                "finance.savings_goal": "savings_create",
                "finance.transfer": "transfer",
                "task.delete": "task_delete",
                "finance.delete_debt": "debt_delete",
                "finance.delete_debt_repayment": "debt_repayment_delete",
                "finance.delete_savings_contribution": "savings_contribution_delete",
                "finance.delete_budget_alert": "budget_alert_delete",
                "cross.delete_plan": "plan_delete",
                "task.delete_work_session": "work_session_delete",
            }
            for intent, questions in cases.items():
                entries = []
                for index, case in enumerate(questions):
                    question = case["question"]
                    user_id = f"intent-qa-{intent}-{index}"
                    idempotency_key = f"intent-qa-{intent}-{index}"
                    slots = main.parse_slots_from_text(question, intent)
                    _seed_user(user_id, slots, intent)
                    response = client.post(
                        "/api/v1/chat",
                        json={
                            "text": question,
                            "session_id": f"{intent}-{index}",
                            "user_id": user_id,
                            "idempotency_key": idempotency_key,
                        },
                    )
                    if response.is_error:
                        raise RuntimeError(
                            f"Chat QA failed for {intent} example {index + 1}: "
                            f"HTTP {response.status_code}: {response.text}"
                        )
                    result = response.json()
                    statuses[result["status"]] += 1
                    routes[result["route"]] += 1
                    matched_labels += result["intent"] == intent
                    if result["status"] == "BLOCKED":
                        data = result.get("data") or {}
                        action = data.get("hitl_action") or approval_actions.get(intent)
                        payload = data.get("hitl_payload") or result.get("slots") or {}
                        key = data.get("idempotency_key") or idempotency_key
                        if action and payload and key:
                            approval = client.post(
                                "/api/v1/hitl/approve",
                                json={
                                    "user_id": user_id,
                                    "action": action,
                                    "payload": payload,
                                    "idempotency_key": key,
                                },
                            )
                            approvals[str(approval.status_code)] += 1
                            if approval.status_code != 200:
                                approval_failures.append(
                                    f"{intent}: {question} -> {approval.status_code} {approval.text}; "
                                    f"payload={payload}"
                                )
                    entries.append(
                        (
                            question,
                            case["classified_intent"],
                            float(case["confidence"]),
                            result["intent"],
                            result["route"],
                            result["status"],
                            str(result["reply"]).strip(),
                        )
                    )
                results[intent] = entries
        engine.dispose()
    if approval_failures:
        raise RuntimeError("HITL approvals failed:\n" + "\n".join(approval_failures))

    lines = [
        "# Intent integration test results",
        "",
        "Generated by sending three corpus utterances per intent to `POST /api/v1/chat` using an isolated SQLite database, the loaded Kev model, and the configured local Ollama model. Each utterance uses an isolated test user with fixture records. BLOCKED actions are confirmed through the approval API.",
        "",
        f"- Kev checkpoint: `{main.MODEL_PATH.name}`",
        "- Utterances: 333 (3 for each of 111 intents)",
        f"- Expected intents matched by chat: {matched_labels}/333",
        f"- Chat response statuses: {dict(sorted(statuses.items()))}",
        f"- Chat routes: {dict(sorted(routes.items()))}",
        f"- HITL confirmation HTTP statuses: {dict(sorted(approvals.items()))}",
        "- External calendar/email, live market, currency, tax, and investment services remain intentionally deferred; their replies state that they are not connected.",
        "",
    ]
    for intent, entries in sorted(results.items()):
        lines.extend([f"## `{intent}`", ""])
        for index, (question, classified, confidence, actual, route, status, reply) in enumerate(entries, start=1):
            lines.extend(
                [
                    f"{index}. **Question:** {question}",
                    f"   **Expected / Kev / confidence:** `{intent}` / `{classified}` / `{confidence:.4f}`",
                    f"   **Chat intent / route / status:** `{actual}` / `{route}` / `{status}`",
                    f"   **System reply:** {reply}",
                ]
            )
        lines.append("")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    return f"Generated {REPORT} ({sum(statuses.values())} utterances; {dict(statuses)}; HITL {dict(approvals)})."


if __name__ == "__main__":
    print(_run())
