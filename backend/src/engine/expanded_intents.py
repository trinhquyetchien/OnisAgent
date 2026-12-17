"""Read-only responses for the expanded finance and work intent taxonomy."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from src.database.domain_storage import DomainStorage
from src.engine.response_templates import format_currency


FINANCE_INTENTS = {
    "finance.query_income", "finance.query_expense", "finance.query_category_total",
    "finance.query_budget", "finance.query_savings_progress", "finance.compare_periods",
    "finance.top_expenses", "finance.query_recurring_bills", "finance.affordability_check",
    "finance.savings_projection", "finance.tax_question", "finance.market_price",
    "finance.exchange_rate", "finance.investment_question",
}
TASK_INTENTS = {
    "task.query_overdue", "task.query_upcoming", "task.query_priority",
    "task.query_recurring", "task.query_project", "task.summary",
    "task.prioritize", "task.estimate_workload", "task.find_free_time",
    "task.external_calendar", "task.external_email",
}
EXPANDED_READ_ONLY_INTENTS = FINANCE_INTENTS | TASK_INTENTS


def _date(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _task_lines(tasks: list[dict[str, Any]], limit: int = 5) -> str:
    lines = []
    for task in tasks[:limit]:
        due = task.get("deadline") or task.get("due_date")
        lines.append(f"{task.get('title', 'Công việc')}" + (f" (hạn {due})" if due else ""))
    return "; ".join(lines) if lines else "không có mục phù hợp"


def _transaction_lines(transactions: list[dict[str, Any]], limit: int = 5) -> str:
    lines = [
        f"{row.get('description', 'Giao dịch')}: {format_currency(Decimal(row['amount']))}"
        for row in transactions[:limit]
    ]
    return "; ".join(lines) if lines else "không có giao dịch phù hợp"


def execute_expanded_intent(
    intent: str, slots: dict[str, Any], user_id: str, storage: DomainStorage
) -> tuple[str, dict[str, Any] | None, list[str]]:
    """Return local data or a capability limit; never modify stored records."""
    if intent not in EXPANDED_READ_ONLY_INTENTS:
        raise ValueError(f"Unsupported expanded intent: {intent}")

    if intent in {"finance.market_price", "finance.exchange_rate"}:
        return "Chưa kết nối nguồn giá hoặc tỷ giá thời gian thực. Hãy kiểm tra tại nguồn dữ liệu bạn tin cậy.", None, []
    if intent == "finance.tax_question":
        return "Chưa có dữ liệu quy định thuế cập nhật để trả lời chính xác. Bạn có thể tra cứu cổng thông tin thuế chính thức hoặc hỏi chuyên gia thuế.", None, []
    if intent == "finance.investment_question":
        return "Mình chưa có dữ liệu thị trường và hồ sơ rủi ro của bạn để đưa ra khuyến nghị đầu tư cụ thể.", None, []
    if intent in {"task.external_calendar", "task.external_email"}:
        return "Chức năng kết nối lịch hoặc email bên ngoài chưa được thiết lập; mình chưa thực hiện yêu cầu này.", None, []
    if intent == "task.find_free_time":
        return "Chưa có dữ liệu lịch theo khung giờ để tìm thời gian trống chính xác.", None, []

    if intent.startswith("finance."):
        transactions = storage.list_transactions(user_id)
        income = [row for row in transactions if row["type"] == "income"]
        expenses = [row for row in transactions if row["type"] == "expense"]
        if intent in {"finance.query_income", "finance.query_expense"}:
            selected = income if intent == "finance.query_income" else expenses
            total = sum((Decimal(row["amount"]) for row in selected), Decimal(0))
            label = "thu nhập" if selected is income else "chi tiêu"
            return f"Tổng {label} đã ghi: {format_currency(total)} ({len(selected)} giao dịch). {_transaction_lines(selected)}.", {"total": str(total), "transactions": selected}, []
        if intent == "finance.top_expenses":
            selected = sorted(expenses, key=lambda row: Decimal(row["amount"]), reverse=True)[:5]
            return f"Các khoản chi lớn nhất: {_transaction_lines(selected)}.", {"transactions": selected}, []
        if intent == "finance.query_category_total":
            category = str(slots.get("category", "")).strip()
            if not category:
                return "Bạn muốn xem tổng chi của danh mục nào?", {"needs_clarification": True, "missing_slot": "category"}, []
            selected = [row for row in expenses if category.casefold() in row["category"].casefold()]
            total = sum((Decimal(row["amount"]) for row in selected), Decimal(0))
            return f"Tổng chi cho {category}: {format_currency(total)}. {_transaction_lines(selected)}.", {"category": category, "total": str(total), "transactions": selected}, []
        if intent == "finance.affordability_check":
            amount = slots.get("amount")
            if amount is None:
                return "Bạn định chi bao nhiêu?", {"needs_clarification": True, "missing_slot": "amount"}, []
            balance = storage.summary(user_id)["balance"]
            enough = balance >= Decimal(str(amount))
            return ("Số dư đã ghi đủ cho khoản chi này." if enough else "Số dư đã ghi chưa đủ cho khoản chi này."), {"recorded_balance": str(balance), "requested_amount": str(amount), "affordable": enough}, []
        if intent == "finance.savings_projection":
            goals = storage.list_records("savings_goals", user_id)
            if not goals:
                return "Bạn chưa lưu mục tiêu tiết kiệm nào để dự báo.", {"goals": []}, []
            projections = []
            for goal in goals:
                target = Decimal(str(goal.get("target_amount", "0")))
                current = Decimal(str(goal.get("current_amount", "0")))
                monthly = Decimal(str(goal.get("monthly_contribution", "0")))
                remaining = max(target - current, Decimal(0))
                months = (
                    int((remaining / monthly).to_integral_value(rounding="ROUND_CEILING"))
                    if monthly > 0 else None
                )
                projections.append({
                    "goal": goal,
                    "remaining_amount": str(remaining),
                    "months_remaining": months,
                })
            first = projections[0]
            remaining = Decimal(first["remaining_amount"])
            if first["months_remaining"] is None:
                reply = (
                    f"Mục tiêu “{first['goal'].get('title', first['goal'].get('goal_name', 'tiết kiệm'))}” "
                    f"còn thiếu {format_currency(remaining)}. Chưa có mức góp hàng tháng để ước tính thời gian."
                )
            else:
                reply = (
                    f"Mục tiêu “{first['goal'].get('title', first['goal'].get('goal_name', 'tiết kiệm'))}” "
                    f"còn thiếu {format_currency(remaining)}, dự kiến đạt sau khoảng {first['months_remaining']} tháng."
                )
            return reply, {"projections": projections}, []
        if intent == "finance.compare_periods":
            now = datetime.now(timezone.utc)
            current_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            previous_start = (current_start - timedelta(days=1)).replace(day=1)
            def totals(start: datetime, end: datetime) -> dict[str, Decimal]:
                selected = [
                    row for row in transactions
                    if (created := _date(row.get("created_at"))) is not None
                    and start <= created < end
                ]
                return {
                    kind: sum((Decimal(row["amount"]) for row in selected if row["type"] == kind), Decimal(0))
                    for kind in ("income", "expense")
                }
            current = totals(current_start, now + timedelta(microseconds=1))
            previous = totals(previous_start, current_start)
            data = {
                "current_period": {"start": current_start.isoformat(), **{key: str(value) for key, value in current.items()}},
                "previous_period": {"start": previous_start.isoformat(), **{key: str(value) for key, value in previous.items()}},
            }
            return (
                f"Tháng này: thu {format_currency(current['income'])}, chi {format_currency(current['expense'])}; "
                f"tháng trước: thu {format_currency(previous['income'])}, chi {format_currency(previous['expense'])}.",
                data,
                [],
            )
        collection = {
            "finance.query_budget": "budgets",
            "finance.query_savings_progress": "savings_goals",
            "finance.query_recurring_bills": "reminders",
        }.get(intent)
        records = storage.list_records(collection, user_id) if collection else []
        if intent == "finance.query_recurring_bills":
            records = [record for record in records if record.get("recurrence") or record.get("bill_name")]
        if intent == "finance.query_savings_progress":
            progress = []
            for record in records:
                target = Decimal(str(record.get("target_amount", "0")))
                current = Decimal(str(record.get("current_amount", "0")))
                progress.append({
                    "goal": record,
                    "remaining_amount": str(max(target - current, Decimal(0))),
                    "progress_percent": float(current / target * 100) if target > 0 else 0,
                })
            summary = "; ".join(
                f"{item['goal'].get('title', item['goal'].get('goal_name', 'Mục tiêu'))}: "
                f"{item['progress_percent']:.0f}% (còn {format_currency(Decimal(item['remaining_amount']))})"
                for item in progress[:5]
            ) or "chưa có mục tiêu tiết kiệm"
            return f"Tiến độ {len(progress)} mục tiêu: {summary}.", {"records": records, "progress": progress}, []
        if intent == "finance.query_budget":
            summary = "; ".join(
                f"{record.get('category', record.get('title', 'Ngân sách'))}: "
                f"{format_currency(Decimal(str(record.get('limit_amount', record.get('amount', 0)))))}"
                for record in records[:5]
            ) or "chưa có ngân sách nào được lưu"
            return f"Ngân sách đã lưu ({len(records)}): {summary}.", {"records": records}, []
        summary = "; ".join(
            str(record.get("bill_name", record.get("title", "Nhắc nhở"))) for record in records[:5]
        ) or "chưa có hóa đơn định kỳ"
        return f"Hóa đơn định kỳ đã lưu ({len(records)}): {summary}.", {"records": records}, []

    tasks = storage.list_tasks(user_id, status="all")
    pending = [task for task in tasks if task["status"] == "pending"]
    now = datetime.now(timezone.utc)
    if intent in {"task.query_overdue", "task.query_upcoming"}:
        selected = []
        for task in pending:
            due = _date(task.get("deadline") or task.get("due_date"))
            if due and ((due < now) if intent == "task.query_overdue" else (now <= due <= now + timedelta(days=7))):
                selected.append(task)
        return f"Có {len(selected)} công việc {'quá hạn' if intent == 'task.query_overdue' else 'sắp đến hạn trong 7 ngày'}: {_task_lines(selected)}.", {"tasks": selected}, []
    if intent == "task.query_priority":
        selected = [task for task in pending if str(task.get("priority", "")).casefold() in {"high", "urgent", "cao", "khẩn cấp"}]
        return f"Có {len(selected)} công việc ưu tiên cao: {_task_lines(selected)}.", {"tasks": selected}, []
    if intent == "task.query_recurring":
        selected = [task for task in tasks if task.get("recurrence")]
        return f"Có {len(selected)} công việc lặp lại: {_task_lines(selected)}.", {"tasks": selected}, []
    if intent == "task.query_project":
        project = str(slots.get("project", "")).strip()
        if not project:
            projects = sorted({
                str(task["project"]).strip()
                for task in tasks
                if task.get("project") and str(task["project"]).strip()
            })
            if not projects:
                return "Chưa có dự án nào được gắn với công việc đã lưu.", {"projects": [], "tasks": []}, []
            selected = [task for task in tasks if task.get("project")]
            return f"Có {len(projects)} dự án: {', '.join(projects[:5])}.", {"projects": projects, "tasks": selected}, []
        selected = [task for task in tasks if project.casefold() in str(task.get("project", "")).casefold()]
        return f"Dự án {project} có {len(selected)} công việc: {_task_lines(selected)}.", {"project": project, "tasks": selected}, []
    if intent == "task.summary":
        completed = sum(task["status"] == "completed" for task in tasks)
        return f"Bạn có {len(tasks)} công việc: {completed} đã xong, {len(pending)} đang chờ.", {"total": len(tasks), "completed": completed, "pending": len(pending)}, []
    if intent == "task.prioritize":
        ordered = sorted(pending, key=lambda task: (str(task.get("priority", "")).casefold() not in {"high", "urgent", "cao", "khẩn cấp"}, _date(task.get("deadline") or task.get("due_date")) or datetime.max.replace(tzinfo=timezone.utc)))
        return f"Gợi ý thứ tự xử lý: {_task_lines(ordered)}.", {"tasks": ordered}, []
    return "Chưa có ước lượng thời lượng cho các công việc đã lưu để tính tổng khối lượng.", None, []
