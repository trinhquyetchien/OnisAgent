"""Runtime boundary for the 41 labels added to the 100-intent classifier.

Only operations backed by current data are executed. Other labels explicitly
report unavailable capability, so recognition never pretends to mutate data.
"""
from __future__ import annotations

from typing import Any

from src.database.domain_storage import DomainStorage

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
IMPLEMENTED_100 = {"finance.get_transaction", "task.get", "task.get_event", "task.list_reminders"}


def execute_intent_100(
    intent: str, slots: dict[str, Any], user_id: str, storage: DomainStorage
) -> tuple[str, dict[str, Any] | None, list[str]]:
    if intent not in NEW_100_INTENTS:
        raise ValueError(f"Unsupported 100-intent label: {intent}")
    if intent == "finance.get_transaction":
        transactions = storage.list_transactions(user_id)
        if not transactions:
            return "Bạn chưa có giao dịch nào được lưu.", {"transaction": None}, []
        return "Đây là giao dịch gần nhất đã lưu.", {"transaction": transactions[-1]}, []
    if intent == "task.get":
        task_id = slots.get("task_id")
        if not task_id:
            return "Hãy chọn hoặc cung cấp mã công việc để xem chi tiết.", None, []
        tasks = storage.list_tasks(user_id, status="all")
        task = next((row for row in tasks if row["id"] == task_id), None)
        return ("Đây là chi tiết công việc." if task else "Không tìm thấy công việc này."), {"task": task}, []
    if intent == "task.get_event":
        events = [row for row in storage.list_tasks(user_id, status="all") if row.get("is_event")]
        return f"Bạn có {len(events)} sự kiện đã lưu trong ứng dụng.", {"events": events}, []
    if intent == "task.list_reminders":
        reminders = storage.list_records("reminders", user_id)
        return f"Bạn có {len(reminders)} lời nhắc đã lưu.", {"reminders": reminders}, []
    if intent == "finance.calculate_saving_interest":
        return "Chưa tính lãi: hãy cung cấp số tiền gốc, lãi suất, kỳ hạn và cách nhập lãi để tính chính xác.", {"implemented": False}, []
    if intent in {"system.confirm_action", "system.reject_action"}:
        return "Chưa thực hiện: vui lòng xác nhận hoặc hủy ngay trong bước đang chờ của thao tác gốc.", {"implemented": False}, []
    return "Chưa thực hiện: chức năng này hiện mới được nhận diện, chưa có xử lý an toàn qua chat.", {"implemented": False}, []
