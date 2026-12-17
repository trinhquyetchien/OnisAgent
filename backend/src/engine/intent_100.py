"""Database-backed handlers for the 41 labels added to the 100-intent model."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from src.database.domain_storage import DomainStorage
from src.engine.response_templates import format_currency

FINANCE_100 = {
    "finance.update_transaction", "finance.delete_transaction", "finance.get_transaction",
    "finance.categorize_transaction", "finance.record_refund", "finance.spending_trend",
    "finance.unusual_spending", "finance.delete_budget", "finance.remaining_budget",
    "finance.check_budget_limit", "finance.allocate_budget", "finance.forecast_budget",
    "finance.set_budget_alert", "finance.update_saving_goal", "finance.delete_saving_goal",
    "finance.add_saving_contribution", "finance.withdraw_savings", "finance.calculate_saving_interest",
}
TASK_100 = {
    "task.update", "task.reopen", "task.get", "task.set_priority", "task.set_deadline",
    "task.create_subtask", "task.assign", "task.update_event", "task.delete_event",
    "task.get_event", "task.detect_schedule_conflict", "task.update_reminder",
    "task.delete_reminder", "task.snooze_reminder", "task.complete_reminder",
    "task.break_down", "task.record_work_session", "task.list_reminders",
}
SYSTEM_100 = {
    "system.remember_information", "system.forget_information", "system.recall_information",
    "system.confirm_action", "system.reject_action",
}
NEW_100_INTENTS = FINANCE_100 | TASK_100 | SYSTEM_100
IMPLEMENTED_100 = NEW_100_INTENTS


def _clarify(message: str, missing_slot: str) -> tuple[str, dict[str, Any], list[str]]:
    return message, {"needs_clarification": True, "missing_slot": missing_slot}, []


def _amount(slots: dict[str, Any], *names: str) -> Decimal | None:
    for name in names:
        value = slots.get(name)
        if value is not None and str(value).strip():
            try:
                amount = Decimal(str(value))
                if amount.is_finite() and amount > 0:
                    return amount
            except (InvalidOperation, ValueError):
                pass
    return None


def _pick(
    records: list[dict[str, Any]],
    slots: dict[str, Any],
    *,
    ids: tuple[str, ...],
    names: tuple[str, ...],
) -> dict[str, Any] | None:
    for key in ids:
        value = slots.get(key)
        if value:
            found = next((row for row in records if str(row.get("id")) == str(value)), None)
            if found:
                return found
    query = next((str(slots[key]).strip() for key in names if slots.get(key)), "")
    if query:
        folded = query.casefold()
        found = next(
            (row for row in records
             if any(folded in str(row.get(key, "")).casefold() for key in names)),
            None,
        )
        return found if found is not None or len(records) != 1 else records[0]
    return records[-1] if len(records) == 1 else None


def _money_total(rows: list[dict[str, Any]], key: str) -> Decimal:
    return sum((Decimal(str(row.get(key, "0"))) for row in rows), Decimal(0))


def _month_range(now: datetime) -> tuple[datetime, datetime]:
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start, end


def _month_expenses(storage: DomainStorage, user_id: str, now: datetime) -> list[dict[str, Any]]:
    start, end = _month_range(now)
    return [
        row for row in storage.list_transactions(user_id)
        if row.get("type") == "expense"
        and start <= datetime.fromisoformat(row["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc) < end
    ]


def _match_transaction(
    storage: DomainStorage, user_id: str, slots: dict[str, Any]
) -> dict[str, Any] | None:
    rows = storage.list_transactions(user_id)
    if slots.get("latest_transaction") and rows:
        return rows[-1]
    return _pick(
        rows,
        slots,
        ids=("transaction_id", "record_id", "id"),
        names=("transaction_query", "keyword", "description"),
    )


def _match_task(
    storage: DomainStorage, user_id: str, slots: dict[str, Any]
) -> dict[str, Any] | None:
    return _pick(
        storage.list_tasks(user_id, status="all"),
        slots,
        ids=("task_id", "record_id", "id"),
        names=("task_query", "title", "keyword"),
    )


def _match_record(
    storage: DomainStorage,
    collection: str,
    user_id: str,
    slots: dict[str, Any],
    *,
    ids: tuple[str, ...] = ("record_id", "id"),
    names: tuple[str, ...] = ("title", "name", "goal_name", "category", "person", "bill_name"),
) -> dict[str, Any] | None:
    return _pick(storage.list_records(collection, user_id), slots, ids=ids, names=names)


def _confirm(
    message: str, action: str, payload: dict[str, Any]
) -> tuple[str, dict[str, Any], list[str]]:
    return (
        message,
        {"requires_confirmation": True, "hitl_action": action, "hitl_payload": payload},
        ["Xác nhận", "Hủy bỏ"],
    )


def execute_intent_100(
    intent: str, slots: dict[str, Any], user_id: str, storage: DomainStorage
) -> tuple[str, dict[str, Any] | None, list[str]]:
    """Execute local intent actions against the authenticated user's records."""
    if intent not in NEW_100_INTENTS:
        raise ValueError(f"Unsupported 100-intent label: {intent}")

    if intent == "finance.get_transaction":
        rows = storage.list_transactions(user_id)
        if not rows:
            return "Bạn chưa có giao dịch nào được lưu.", {"transaction": None}, []
        latest = rows[-1]
        return (
            f"Giao dịch gần nhất: {latest.get('description', 'Giao dịch')} — "
            f"{format_currency(Decimal(latest['amount']))}, danh mục {latest.get('category', 'chưa phân loại')}.",
            {"transaction": latest},
            [],
        )

    if intent in {"finance.update_transaction", "finance.categorize_transaction"}:
        row = _match_transaction(storage, user_id, slots)
        if row is None:
            return _clarify("Bạn muốn sửa giao dịch nào? Hãy nêu mô tả hoặc mã giao dịch.", "transaction_name")
        updates: dict[str, Any] = {}
        amount = _amount(slots, "new_amount", "amount")
        if amount is not None:
            updates["amount"] = amount
        category = slots.get("new_category") or slots.get("category")
        if category and str(category).casefold() not in {"khác", "all", "tất cả"}:
            updates["category"] = str(category).strip()
        description = slots.get("new_description")
        if description:
            updates["description"] = str(description).strip()
        if not updates:
            return _clarify("Bạn muốn đổi số tiền, mô tả hay danh mục của giao dịch?", "update_fields")
        changed = storage.update_transaction(user_id, row["id"], updates)
        if intent == "finance.categorize_transaction" and updates.get("category"):
            message = f"Đã chuyển “{changed.get('description', 'giao dịch')}” sang danh mục {changed['category']}."
        else:
            message = f"Đã cập nhật giao dịch “{changed.get('description', 'đã chọn')}”."
        return message, {"transaction": changed}, []

    if intent == "finance.delete_transaction":
        row = _match_transaction(storage, user_id, slots)
        if row is None:
            return _clarify("Bạn muốn xóa giao dịch nào? Hãy nêu mô tả hoặc mã giao dịch.", "transaction_name")
        return _confirm(
            f"Xác nhận xóa giao dịch “{row['description']}” trị giá {row['amount']}?",
            "transaction_delete",
            {"transaction_id": row["id"]},
        )

    if intent == "finance.record_refund":
        amount = _amount(slots, "amount")
        if amount is None:
            return _clarify("Khoản hoàn tiền là bao nhiêu?", "amount")
        description = str(slots.get("description") or slots.get("note") or "Hoàn tiền")
        row = storage.add_transaction(
            user_id,
            amount=amount,
            transaction_type="income",
            description=description,
            category="Hoàn tiền",
        )
        return "Đã ghi nhận khoản hoàn tiền vào thu nhập.", {"transaction": row}, []

    if intent == "finance.spending_trend":
        now = datetime.now(timezone.utc)
        rows = [
            row for row in storage.list_transactions(user_id)
            if row.get("type") == "expense"
        ]
        current_start, current_end = _month_range(now)
        previous_start = (current_start - timedelta(days=1)).replace(day=1)
        current = [
            row for row in rows
            if current_start <= datetime.fromisoformat(row["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc) < current_end
        ]
        previous = [
            row for row in rows
            if previous_start <= datetime.fromisoformat(row["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc) < current_start
        ]
        current_total = _money_total(current, "amount")
        previous_total = _money_total(previous, "amount")
        change = current_total - previous_total
        trend = "tăng" if change > 0 else "giảm" if change < 0 else "không đổi"
        return (
            f"Chi tiêu tháng này {trend} {abs(change)} so với tháng trước "
            f"(tháng này {current_total}, tháng trước {previous_total}).",
            {"current_total": str(current_total), "previous_total": str(previous_total), "difference": str(change)},
            [],
        )

    if intent == "finance.unusual_spending":
        expenses = [
            row for row in storage.list_transactions(user_id)
            if row.get("type") == "expense"
        ]
        if not expenses:
            return "Chưa có khoản chi để phân tích bất thường.", {"unusual": []}, []
        latest = expenses[-1]
        previous = expenses[:-1]
        average = _money_total(previous, "amount") / len(previous) if previous else Decimal(0)
        latest_amount = Decimal(str(latest["amount"]))
        unusual = bool(average and latest_amount >= average * Decimal("2"))
        message = (
            f"Khoản chi gần nhất {latest_amount} cao hơn ít nhất gấp đôi mức trung bình {average}."
            if unusual
            else "Chưa thấy khoản chi nào cao gấp đôi mức trung bình của các giao dịch đã ghi."
        )
        return message, {"unusual": [latest] if unusual else [], "average_expense": str(average)}, []

    if intent in {
        "finance.delete_budget", "finance.remaining_budget", "finance.check_budget_limit",
        "finance.allocate_budget", "finance.forecast_budget", "finance.set_budget_alert",
    }:
        category = str(slots.get("category") or slots.get("name") or "").strip()
        budgets = storage.list_records("budgets", user_id)
        budget = _pick(
            budgets, {"category": category} if category else {},
            ids=("budget_id", "record_id", "id"), names=("category", "name", "title"),
        )
        if intent == "finance.delete_budget":
            if budget is None:
                return _clarify("Bạn muốn xóa ngân sách nào? Hãy nêu danh mục hoặc mã ngân sách.", "budget_name")
            return _confirm(
                f"Xác nhận xóa ngân sách “{budget.get('category', 'đã chọn')}”?",
                "budget_delete",
                {"record_id": budget["id"]},
            )
        if intent == "finance.set_budget_alert":
            threshold = slots.get("threshold_percent")
            if threshold is None:
                return _clarify("Cảnh báo khi chi tiêu đạt bao nhiêu phần trăm ngân sách?", "threshold_percent")
            alert = storage.add_record(
                "budget_alerts", user_id,
                {"category": category or "all", "threshold_percent": int(threshold), "enabled": True},
            )
            return "Đã lưu cảnh báo ngân sách.", {"alert": alert}, []
        if intent == "finance.allocate_budget":
            amount = _amount(slots, "limit_amount", "amount", "budget_amount")
            if amount is None or not category:
                return _clarify(
                    "Hãy cho biết danh mục và số tiền cần phân bổ.",
                    "category" if not category else "limit_amount",
                )
            created = storage.add_record(
                "budgets", user_id,
                {"category": category, "limit_amount": str(amount), "status": "active"},
            )
            return "Đã lưu khoản phân bổ ngân sách.", {"budget": created}, []
        now = datetime.now(timezone.utc)
        month_expenses = _month_expenses(storage, user_id, now)
        if category:
            month_expenses = [
                row for row in month_expenses
                if category.casefold() in str(row.get("category", "")).casefold()
            ]
        spent = _money_total(month_expenses, "amount")
        limit = Decimal(str(budget.get("limit_amount", budget.get("amount", "0")))) if budget else Decimal(0)
        if intent == "finance.remaining_budget":
            remaining = max(limit - spent, Decimal(0))
            return (
                f"Ngân sách {category or 'đang chọn'} còn {remaining}; đã chi {spent} trên hạn mức {limit}.",
                {"limit": str(limit), "spent": str(spent), "remaining": str(remaining), "budget": budget},
                [],
            )
        if intent == "finance.check_budget_limit":
            exceeded = spent > limit if budget else False
            text = (
                f"Đã vượt hạn mức {category}: chi {spent}, hạn mức {limit}."
                if exceeded else f"Chưa vượt hạn mức {category or 'đang chọn'}; đã chi {spent}, hạn mức {limit}."
            )
            return text, {"spent": str(spent), "limit": str(limit), "exceeded": exceeded}, []
        if intent == "finance.forecast_budget":
            start, end = _month_range(now)
            elapsed = max((now - start).days + 1, 1)
            total_days = (end - start).days
            forecast = spent * Decimal(total_days) / Decimal(elapsed)
            return (
                f"Theo tốc độ chi tiêu hiện tại, cuối tháng dự kiến khoảng {forecast}.",
                {"spent": str(spent), "forecast": str(forecast), "budget": budget},
                [],
            )

    if intent in {
        "finance.update_saving_goal", "finance.delete_saving_goal",
        "finance.add_saving_contribution", "finance.withdraw_savings",
    }:
        goal = _match_record(
            storage, "savings_goals", user_id, slots,
            ids=("goal_id", "record_id", "id"),
            names=("goal_name", "title", "name"),
        )
        if goal is None:
            return _clarify("Bạn muốn thao tác với mục tiêu tiết kiệm nào? Hãy nêu tên hoặc mã mục tiêu.", "goal_name")
        if intent == "finance.delete_saving_goal":
            return _confirm(
                f"Xác nhận xóa mục tiêu tiết kiệm “{goal.get('title', goal.get('goal_name', 'đã chọn'))}”?",
                "savings_delete",
                {"record_id": goal["id"]},
            )
        if intent == "finance.update_saving_goal":
            amount = _amount(slots, "target_amount", "new_amount", "amount")
            updates = {}
            if amount is not None:
                updates["target_amount"] = str(amount)
            if slots.get("new_title"):
                updates["title"] = str(slots["new_title"]).strip()
            if not updates:
                return _clarify("Bạn muốn đổi tên hay số tiền mục tiêu?", "update_fields")
            changed = storage.update_record("savings_goals", user_id, goal["id"], updates)
            return "Đã cập nhật mục tiêu tiết kiệm.", {"goal": changed}, []
        amount = _amount(slots, "amount", "contribution")
        if amount is None:
            return _clarify("Bạn muốn thêm hoặc rút bao nhiêu tiền?", "amount")
        current = Decimal(str(goal.get("current_amount", "0")))
        if intent == "finance.withdraw_savings" and amount > current:
            return f"Số dư quỹ hiện tại là {current}, không đủ để rút {amount}.", {"withdrawn": False}, []
        new_amount = current + amount if intent == "finance.add_saving_contribution" else current - amount
        changed = storage.update_record(
            "savings_goals", user_id, goal["id"], {"current_amount": str(new_amount)},
        )
        storage.add_record(
            "savings_contributions", user_id,
            {"goal_id": goal["id"], "goal_name": goal.get("title", goal.get("goal_name")),
             "amount": str(amount if intent == "finance.add_saving_contribution" else -amount)},
        )
        verb = "đã thêm vào" if intent == "finance.add_saving_contribution" else "đã rút khỏi"
        return f"Đã ghi nhận {amount} {verb} quỹ; số dư quỹ là {new_amount}.", {"goal": changed}, []

    if intent == "finance.calculate_saving_interest":
        principal = _amount(slots, "principal", "amount")
        rate = slots.get("annual_rate", slots.get("interest_rate"))
        years = slots.get("years", slots.get("term_years"))
        if principal is None or rate is None or years is None:
            return _clarify("Để tính lãi đơn, hãy cung cấp tiền gốc, lãi suất năm và thời hạn (năm).", "principal")
        try:
            rate_value = Decimal(str(rate)) / Decimal(100)
            year_value = Decimal(str(years))
            if rate_value < 0 or year_value <= 0:
                raise InvalidOperation
            interest = principal * rate_value * year_value
        except (InvalidOperation, ValueError):
            return _clarify("Lãi suất và thời hạn phải là số dương hợp lệ.", "principal")
        total = principal + interest
        return (
            f"Lãi đơn ước tính là {interest}; tổng gốc và lãi là {total}.",
            {"principal": str(principal), "interest": str(interest), "total": str(total), "method": "simple"},
            [],
        )

    if intent == "task.get":
        task = _match_task(storage, user_id, slots)
        if not task:
            return _clarify("Hãy cung cấp tên hoặc mã công việc cần xem.", "title")
        deadline = task.get("deadline") or task.get("due_date") or "chưa đặt hạn"
        return (
            f"Công việc “{task.get('title', 'Chưa có tên')}”: trạng thái {task.get('status', 'pending')}, "
            f"ưu tiên {task.get('priority', 'chưa đặt')}, hạn {deadline}.",
            {"task": task},
            [],
        )

    if intent in {"task.update", "task.reopen", "task.set_priority", "task.set_deadline", "task.assign"}:
        task = _match_task(storage, user_id, slots)
        if not task:
            if intent == "task.assign" and slots.get("create_task") and slots.get("assignee") and slots.get("title"):
                created = storage.add_task(
                    user_id,
                    {
                        "title": str(slots["title"]),
                        "assignee": str(slots["assignee"]),
                        "category": str(slots.get("category") or "Chung"),
                    },
                )
                return "Đã tạo và giao công việc.", {"task": created}, []
            return _clarify("Bạn muốn cập nhật công việc nào? Hãy nêu tên hoặc mã công việc.", "title")
        updates: dict[str, Any] = {}
        if intent == "task.reopen":
            status = "pending"
        else:
            status = str(task.get("status", "pending"))
            if intent == "task.set_priority":
                priority = slots.get("priority")
                if not priority:
                    return _clarify("Bạn muốn đặt mức ưu tiên nào?", "priority")
                updates["priority"] = priority
            elif intent == "task.set_deadline":
                deadline = slots.get("deadline") or slots.get("new_deadline")
                if not deadline:
                    return _clarify("Bạn muốn đặt deadline vào thời gian nào?", "deadline")
                updates["deadline"] = deadline
            elif intent == "task.assign":
                assignee = slots.get("assignee")
                if not assignee:
                    return _clarify("Bạn muốn giao công việc cho ai?", "assignee")
                updates["assignee"] = assignee
            else:
                for key in ("title", "description", "deadline", "priority", "category", "is_important"):
                    if key in slots and slots[key] is not None:
                        updates[key] = slots[key]
                if not updates:
                    return _clarify("Bạn muốn cập nhật nội dung, hạn chót hay mức ưu tiên nào?", "update_fields")
        changed = storage.update_task(user_id, {"task_id": task["id"], **updates}, status)
        if intent == "task.assign":
            message = f"Đã giao công việc “{task.get('title', 'công việc')}” cho {updates['assignee']}."
        elif intent == "task.reopen":
            message = "Đã mở lại công việc."
        else:
            message = "Đã cập nhật công việc."
        return message, {"task": changed}, []

    if intent in {"task.get_event", "task.delete_event", "task.update_event", "task.detect_schedule_conflict"}:
        events = [
            row for row in storage.list_tasks(user_id, status="all")
            if row.get("is_event") is True
        ]
        if intent == "task.get_event":
            summary = "; ".join(
                f"{event.get('title', 'Sự kiện')} ({event.get('start_time') or event.get('deadline') or 'chưa có giờ'})"
                for event in events[:5]
            ) or "chưa có sự kiện nào"
            return f"Bạn có {len(events)} sự kiện đã lưu: {summary}.", {"events": events}, []
        if intent == "task.detect_schedule_conflict":
            target_time = slots.get("start_time") or slots.get("deadline")
            if not target_time:
                return _clarify("Bạn muốn kiểm tra trùng lịch vào thời gian nào?", "start_time")
            conflicts = [
                event for event in events
                if str(event.get("start_time", event.get("deadline", ""))) == str(target_time)
            ]
            return (
                f"{'Có' if conflicts else 'Không có'} sự kiện trùng thời gian đã lưu.",
                {"conflicts": conflicts, "checked_time": target_time},
                [],
            )
        event = _match_task(storage, user_id, {**slots, "title": slots.get("title") or slots.get("event_name")})
        if event is None or event not in events:
            return _clarify("Hãy nêu tên hoặc mã sự kiện cần sửa/xóa.", "title")
        if intent == "task.delete_event":
            return _confirm(
                f"Xác nhận xóa sự kiện “{event['title']}”?",
                "event_delete",
                {"task_id": event["id"]},
            )
        updates = {
            key: slots[key] for key in ("title", "description", "start_time", "deadline", "location")
            if slots.get(key) is not None
        }
        if not updates:
            return _clarify("Bạn muốn thay đổi nội dung hay thời gian sự kiện?", "update_fields")
        changed = storage.update_task(user_id, {"task_id": event["id"], **updates}, str(event.get("status", "pending")))
        return "Đã cập nhật sự kiện.", {"event": changed}, []

    if intent in {"task.create_subtask", "task.break_down"}:
        parent = _match_task(storage, user_id, slots)
        if parent is None:
            return _clarify("Hãy cung cấp tên hoặc mã công việc cha để gắn các bước con.", "parent_title")
        steps = slots.get("steps")
        if not isinstance(steps, list):
            raw_steps = str(slots.get("subtasks") or slots.get("steps_text") or "")
            steps = [part.strip(" .-") for part in raw_steps.replace(" sau đó ", ",").split(",") if part.strip(" .-")]
        if not steps:
            title = slots.get("subtask_title")
            steps = [str(title)] if title else []
        if not steps:
            return _clarify("Hãy nêu tên ít nhất một bước công việc cần tạo.", "steps")
        created = [
            storage.add_task(user_id, {"title": str(step), "parent_id": parent["id"], "category": parent.get("category", "Chung")})
            for step in steps
        ]
        return f"Đã tạo {len(created)} công việc con cho “{parent['title']}”.", {"parent": parent, "subtasks": created}, []

    if intent == "task.record_work_session":
        duration = slots.get("duration_minutes")
        if duration is None:
            return _clarify("Bạn đã làm công việc nào và trong bao lâu?", "duration_minutes")
        session = storage.add_record(
            "work_sessions", user_id,
            {"task_id": slots.get("task_id"), "title": slots.get("title", "Phiên làm việc"),
             "duration_minutes": int(duration), "note": slots.get("note")},
        )
        return "Đã lưu phiên làm việc.", {"work_session": session}, []

    if intent == "task.list_reminders":
        reminders = storage.list_records("reminders", user_id)
        summary = "; ".join(
            f"{item.get('title', item.get('bill_name', 'Lời nhắc'))}"
            + (f" ({item.get('due_date')})" if item.get("due_date") else "")
            for item in reminders[:5]
        ) or "chưa có lời nhắc nào"
        return f"Bạn có {len(reminders)} lời nhắc đã lưu: {summary}.", {"reminders": reminders}, []

    if intent in {"task.update_reminder", "task.delete_reminder", "task.snooze_reminder", "task.complete_reminder"}:
        reminder = _match_record(
            storage, "reminders", user_id, slots,
            ids=("reminder_id", "record_id", "id"),
            names=("reminder_name", "title", "name", "bill_name", "keyword"),
        )
        if reminder is None:
            return _clarify("Hãy nêu tên hoặc mã lời nhắc cần thao tác.", "title")
        if intent == "task.delete_reminder":
            return _confirm(
                f"Xác nhận xóa lời nhắc “{reminder.get('title', reminder.get('bill_name', 'đã chọn'))}”?",
                "reminder_delete",
                {"record_id": reminder["id"]},
            )
        if intent == "task.snooze_reminder":
            minutes = int(slots.get("snooze_minutes", 15))
            changed = storage.update_record(
                "reminders", user_id, reminder["id"],
                {"snoozed_until": (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()},
            )
            return f"Đã hoãn lời nhắc {minutes} phút.", {"reminder": changed}, []
        if intent == "task.complete_reminder":
            updates = {"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()}
        else:
            updates = {
                key: slots[key] for key in ("title", "due_date", "time", "recurrence", "note")
                if slots.get(key) is not None
            }
            if not updates:
                return _clarify("Bạn muốn thay đổi nội dung hay thời gian lời nhắc?", "update_fields")
        changed = storage.update_record("reminders", user_id, reminder["id"], updates)
        return "Đã cập nhật lời nhắc.", {"reminder": changed}, []

    if intent in {"system.remember_information", "system.forget_information", "system.recall_information"}:
        memories = storage.list_records("user_memories", user_id)
        query = str(slots.get("memory") or slots.get("keyword") or slots.get("note") or "").strip()
        if intent == "system.remember_information":
            if not query:
                return _clarify("Bạn muốn mình ghi nhớ thông tin gì?", "memory")
            memory = storage.add_record("user_memories", user_id, {"content": query})
            return "Đã ghi nhớ thông tin này trong tài khoản của bạn.", {"memory": memory}, []
        matches = [
            item for item in memories
            if not query or query.casefold() in str(item.get("content", "")).casefold()
        ]
        if intent == "system.recall_information":
            summary = "; ".join(str(item.get("content", "")) for item in matches[:5]) or "chưa có thông tin phù hợp"
            return (
                f"Tìm thấy {len(matches)} thông tin đã ghi nhớ: {summary}.",
                {"memories": matches},
                [],
            )
        if not matches:
            return "Không tìm thấy thông tin phù hợp để quên.", {"deleted": 0}, []
        deleted = [storage.delete_record("user_memories", user_id, item["id"]) for item in matches]
        return f"Đã xóa {len(deleted)} thông tin khỏi bộ nhớ.", {"deleted": len(deleted)}, []

    if intent in {"system.confirm_action", "system.reject_action"}:
        return (
            (
                "Thao tác chưa được thực hiện. Hãy bấm “Hủy” trên thẻ xác nhận đang chờ."
                if intent == "system.reject_action"
                else "Hãy bấm “Xác nhận” trên thẻ thao tác đang chờ để tiếp tục."
            ),
            {"action_completed": False, "confirmation_ui_required": True},
            [],
        )

    raise ValueError(f"No implementation registered for intent: {intent}")
