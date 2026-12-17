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
            return f"Tổng {label} đã ghi: {format_currency(total)} ({len(selected)} giao dịch).", {"total": str(total), "transactions": selected}, []
        if intent == "finance.top_expenses":
            selected = sorted(expenses, key=lambda row: Decimal(row["amount"]), reverse=True)[:5]
            return f"Có {len(selected)} khoản chi lớn nhất trong dữ liệu đã ghi.", {"transactions": selected}, []
        if intent == "finance.query_category_total":
            category = str(slots.get("category", "")).strip()
            if not category:
                return "Bạn muốn xem tổng chi của danh mục nào?", None, []
            selected = [row for row in expenses if category.casefold() in row["category"].casefold()]
            total = sum((Decimal(row["amount"]) for row in selected), Decimal(0))
            return f"Tổng chi cho {category}: {format_currency(total)}.", {"category": category, "total": str(total), "transactions": selected}, []
        if intent == "finance.affordability_check":
            amount = slots.get("amount")
            if amount is None:
                return "Bạn định chi bao nhiêu?", None, []
            balance = storage.summary(user_id)["balance"]
            enough = balance >= Decimal(str(amount))
            return ("Số dư đã ghi đủ cho khoản chi này." if enough else "Số dư đã ghi chưa đủ cho khoản chi này."), {"recorded_balance": str(balance), "requested_amount": str(amount), "affordable": enough}, []
        if intent == "finance.savings_projection":
            return "Để dự tính tiết kiệm, hãy cho biết số tiền mục tiêu, số tiền đã có và mức góp mỗi tháng.", None, []
        if intent == "finance.compare_periods":
            return "Bạn muốn so sánh hai khoảng thời gian nào?", None, []
        collection = {
            "finance.query_budget": "budgets",
            "finance.query_savings_progress": "savings_goals",
            "finance.query_recurring_bills": "reminders",
        }.get(intent)
        records = storage.list_records(collection, user_id) if collection else []
        if intent == "finance.query_recurring_bills":
            records = [record for record in records if record.get("recurrence") or record.get("bill_name")]
        return f"Có {len(records)} mục đã lưu.", {"records": records}, []

    tasks = storage.list_tasks(user_id, status="all")
    pending = [task for task in tasks if task["status"] == "pending"]
    now = datetime.now(timezone.utc)
    if intent in {"task.query_overdue", "task.query_upcoming"}:
        selected = []
        for task in pending:
            due = _date(task.get("deadline") or task.get("due_date"))
            if due and ((due < now) if intent == "task.query_overdue" else (now <= due <= now + timedelta(days=7))):
                selected.append(task)
        return f"Có {len(selected)} công việc {'quá hạn' if intent == 'task.query_overdue' else 'sắp đến hạn trong 7 ngày'}.", {"tasks": selected}, []
    if intent == "task.query_priority":
        selected = [task for task in pending if str(task.get("priority", "")).casefold() in {"high", "urgent", "cao", "khẩn cấp"}]
        return f"Có {len(selected)} công việc ưu tiên cao.", {"tasks": selected}, []
    if intent == "task.query_recurring":
        selected = [task for task in tasks if task.get("recurrence")]
        return f"Có {len(selected)} công việc lặp lại.", {"tasks": selected}, []
    if intent == "task.query_project":
        project = str(slots.get("project", "")).strip()
        if not project:
            return "Bạn muốn xem công việc của dự án nào?", None, []
        selected = [task for task in tasks if project.casefold() in str(task.get("project", "")).casefold()]
        return f"Dự án {project} có {len(selected)} công việc.", {"project": project, "tasks": selected}, []
    if intent == "task.summary":
        completed = sum(task["status"] == "completed" for task in tasks)
        return f"Bạn có {len(tasks)} công việc: {completed} đã xong, {len(pending)} đang chờ.", {"total": len(tasks), "completed": completed, "pending": len(pending)}, []
    if intent == "task.prioritize":
        ordered = sorted(pending, key=lambda task: (str(task.get("priority", "")).casefold() not in {"high", "urgent", "cao", "khẩn cấp"}, _date(task.get("deadline") or task.get("due_date")) or datetime.max.replace(tzinfo=timezone.utc)))
        return f"Gợi ý thứ tự xử lý {len(ordered)} công việc theo mức ưu tiên đã lưu và hạn chót.", {"tasks": ordered}, []
    return "Chưa có ước lượng thời lượng cho các công việc đã lưu để tính tổng khối lượng.", None, []
