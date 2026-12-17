"""Allowlisted, user-scoped database tools for the LLM tool agent."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from src.database.domain_storage import DomainStorage


COLLECTIONS = (
    "budgets",
    "debts",
    "debt_repayments",
    "savings_goals",
    "reminders",
    "plans",
    "work_sessions",
    "savings_contributions",
    "budget_alerts",
    "user_memories",
)

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_finance_summary",
            "description": "Đọc tổng thu, chi và số dư đã ghi của người dùng.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_transactions",
            "description": "Tra cứu giao dịch tài chính của người dùng.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string"},
                    "type": {"type": "string", "enum": ["income", "expense", "transfer", "all"]},
                    "category": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_tasks",
            "description": "Tra cứu công việc và sự kiện nội bộ của người dùng.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string"},
                    "status": {"type": "string", "enum": ["pending", "completed", "cancelled", "all"]},
                    "events_only": {"type": "boolean"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_records",
            "description": "Đọc các khoản nợ, ngân sách, mục tiêu, nhắc nhở, kế hoạch hoặc bộ nhớ đã lưu.",
            "parameters": {
                "type": "object",
                "properties": {
                    "collection": {"type": "string", "enum": list(COLLECTIONS)},
                    "keyword": {"type": "string"},
                },
                "required": ["collection"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_transaction",
            "description": "Ghi một khoản thu hoặc chi được người dùng yêu cầu rõ ràng. Không dùng cho chuyển khoản.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "type": {"type": "string", "enum": ["income", "expense"]},
                    "description": {"type": "string"},
                    "category": {"type": "string"},
                },
                "required": ["amount", "type", "description", "category"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Tạo công việc theo yêu cầu rõ ràng của người dùng.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "deadline": {"type": "string", "description": "ISO 8601 nếu người dùng đã nêu hạn."},
                    "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"]},
                    "description": {"type": "string"},
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_transaction",
            "description": "Cập nhật giao dịch thuộc đúng tài khoản hiện tại.",
            "parameters": {
                "type": "object",
                "properties": {
                    "transaction_id": {"type": "string"},
                    "amount": {"type": "number"},
                    "description": {"type": "string"},
                    "category": {"type": "string"},
                },
                "required": ["transaction_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_task",
            "description": "Cập nhật công việc thuộc đúng tài khoản hiện tại.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "title": {"type": "string"},
                    "deadline": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"]},
                    "status": {"type": "string", "enum": ["pending", "completed", "cancelled"]},
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_record",
            "description": "Tạo mục tiêu tiết kiệm, ngân sách, khoản nợ, nhắc nhở hoặc kế hoạch theo yêu cầu rõ ràng. Với kind=debt chỉ gọi khi đã xác định rõ lend hay borrow; nếu chưa rõ, hỏi lại người dùng.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": ["budget", "debt", "savings_goal", "reminder", "plan", "memory"],
                    },
                    "title": {"type": "string"},
                    "amount": {"type": "number"},
                    "category": {"type": "string"},
                    "person": {"type": "string"},
                    "debt_type": {"type": "string", "enum": ["lend", "borrow"]},
                    "due_date": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["kind"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_record",
            "description": "Cập nhật một bản ghi cụ thể thuộc tài khoản hiện tại.",
            "parameters": {
                "type": "object",
                "properties": {
                    "collection": {"type": "string", "enum": list(COLLECTIONS)},
                    "record_id": {"type": "string"},
                    "updates": {"type": "object"},
                },
                "required": ["collection", "record_id", "updates"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_debt_repayment",
            "description": "Ghi nhận khoản trả nợ cho đúng người và loại nợ.",
            "parameters": {
                "type": "object",
                "properties": {
                    "person": {"type": "string"},
                    "debt_type": {"type": "string", "enum": ["lend", "borrow"]},
                    "amount": {"type": "number"},
                },
                "required": ["person", "debt_type", "amount"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_delete",
            "description": "Yêu cầu xóa có xác nhận người dùng; tuyệt đối không xóa trực tiếp.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": [
                            "task",
                            "transaction",
                            "budget",
                            "debt",
                            "debt_repayment",
                            "savings_goal",
                            "savings_contribution",
                            "budget_alert",
                            "plan",
                            "work_session",
                            "reminder",
                            "event",
                        ],
                    },
                    "record_id": {"type": "string"},
                },
                "required": ["kind", "record_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transfer_money",
            "description": "Chuẩn bị chuyển khoản và bắt buộc chờ xác nhận người dùng.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "from_account": {"type": "string"},
                    "to_account": {"type": "string"},
                },
                "required": ["amount", "from_account", "to_account"],
            },
        },
    },
]


def _text(value: Any, field: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise ValueError(f"{field} phải là chuỗi từ 1 đến {maximum} ký tự.")
    return value.strip()


def _amount(value: Any) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Số tiền không hợp lệ.") from None
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Số tiền phải lớn hơn 0.")
    return amount


def _deadline(value: Any) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValueError("Hạn chót phải là ngày ISO 8601.")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
    except ValueError:
        raise ValueError("Hạn chót phải là ngày ISO 8601.") from None


def _confirmation(action: str, payload: dict[str, Any], message: str) -> dict[str, Any]:
    return {
        "requires_confirmation": True,
        "confirmation": {"action": action, "payload": payload, "message": message},
    }


def _without_owner(record: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if key != "user_id"}


def execute_database_tool(
    name: str,
    arguments: dict[str, Any],
    user_id: str,
    storage: DomainStorage,
) -> dict[str, Any]:
    """Execute one validated tool call, always scoped to the authenticated user."""
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be an object.")

    if name == "get_finance_summary":
        summary = storage.summary(user_id)
        return {key: str(value) for key, value in summary.items()}

    if name == "search_transactions":
        rows = storage.list_transactions(
            user_id,
            category=_text(arguments["category"], "category", maximum=80)
            if arguments.get("category") else None,
            keyword=_text(arguments["keyword"], "keyword", maximum=100)
            if arguments.get("keyword") else None,
        )
        transaction_type = arguments.get("type", "all")
        if transaction_type not in {"income", "expense", "transfer", "all"}:
            raise ValueError("Loại giao dịch không hợp lệ.")
        if transaction_type != "all":
            rows = [row for row in rows if row["type"] == transaction_type]
        return {"transactions": [_without_owner(row) for row in rows[-10:]]}

    if name == "search_tasks":
        task_status = arguments.get("status", "all")
        if task_status not in {"pending", "completed", "cancelled", "all"}:
            raise ValueError("Trạng thái công việc không hợp lệ.")
        rows = storage.list_tasks(
            user_id,
            status=task_status,
            keyword=_text(arguments["keyword"], "keyword", maximum=100)
            if arguments.get("keyword") else None,
        )
        if arguments.get("events_only"):
            rows = [row for row in rows if row.get("is_event") is True]
        return {"tasks": [_without_owner(row) for row in rows[-10:]]}

    if name == "search_records":
        collection = arguments.get("collection")
        if collection not in COLLECTIONS:
            raise ValueError("Loại dữ liệu không được hỗ trợ.")
        rows = storage.list_records(collection, user_id)
        keyword = arguments.get("keyword")
        if keyword:
            folded = str(keyword).casefold()
            rows = [
                row for row in rows
                if folded in str(row).casefold()
            ]
        return {"records": [_without_owner(row) for row in rows[-10:]]}

    if name == "create_transaction":
        transaction_type = arguments.get("type")
        if transaction_type not in {"income", "expense"}:
            raise ValueError("Chỉ có thể ghi khoản thu hoặc chi.")
        transaction = storage.add_transaction(
            user_id,
            amount=_amount(arguments.get("amount")),
            transaction_type=transaction_type,
            description=_text(arguments.get("description"), "description"),
            category=_text(arguments.get("category"), "category", maximum=80),
        )
        return {"created": transaction}

    if name == "create_task":
        title = _text(arguments.get("title"), "title")
        priority = arguments.get("priority", "normal")
        if priority not in {"low", "normal", "high", "urgent"}:
            raise ValueError("Mức ưu tiên không hợp lệ.")
        task = storage.add_task(
            user_id,
            {
                "title": title,
                "priority": priority,
                "description": _text(arguments["description"], "description")
                if arguments.get("description") else None,
                "deadline": _deadline(arguments.get("deadline")),
            },
        )
        return {"created": task}

    if name == "update_transaction":
        transaction_id = _text(arguments.get("transaction_id"), "transaction_id", maximum=100)
        if storage.get_transaction(user_id, transaction_id) is None:
            raise ValueError("Không tìm thấy giao dịch thuộc tài khoản hiện tại.")
        updates: dict[str, Any] = {}
        if arguments.get("amount") is not None:
            updates["amount"] = _amount(arguments["amount"])
        if arguments.get("description") is not None:
            updates["description"] = _text(arguments["description"], "description")
        if arguments.get("category") is not None:
            updates["category"] = _text(arguments["category"], "category", maximum=80)
        if not updates:
            raise ValueError("Không có trường nào cần cập nhật.")
        return {"updated": storage.update_transaction(user_id, transaction_id, updates)}

    if name == "update_task":
        task_id = _text(arguments.get("task_id"), "task_id", maximum=100)
        task = next(
            (row for row in storage.list_tasks(user_id, status="all") if row["id"] == task_id),
            None,
        )
        if task is None:
            raise ValueError("Không tìm thấy công việc thuộc tài khoản hiện tại.")
        updates: dict[str, Any] = {}
        if arguments.get("title") is not None:
            updates["title"] = _text(arguments["title"], "title")
        if arguments.get("deadline") is not None:
            updates["deadline"] = _deadline(arguments["deadline"])
        if arguments.get("priority") is not None:
            priority = arguments["priority"]
            if priority not in {"low", "normal", "high", "urgent"}:
                raise ValueError("Mức ưu tiên không hợp lệ.")
            updates["priority"] = priority
        task_status = arguments.get("status", task["status"])
        if task_status not in {"pending", "completed", "cancelled"}:
            raise ValueError("Trạng thái công việc không hợp lệ.")
        if not updates and task_status == task["status"]:
            raise ValueError("Không có trường nào cần cập nhật.")
        return {"updated": storage.update_task(user_id, {"task_id": task_id, **updates}, task_status)}

    if name == "create_record":
        kind = arguments.get("kind")
        title = _text(arguments.get("title"), "title") if arguments.get("title") else None
        if kind == "budget":
            values = {
                "title": title or _text(arguments.get("category"), "category", maximum=80),
                "category": _text(arguments.get("category"), "category", maximum=80),
                "limit_amount": str(_amount(arguments.get("amount"))),
                "status": "active",
            }
            return {"created": storage.add_record("budgets", user_id, values)}
        if kind == "debt":
            person = _text(arguments.get("person"), "person", maximum=100)
            debt_type = arguments.get("debt_type")
            if debt_type not in {"lend", "borrow"}:
                raise ValueError("Khoản nợ cần debt_type là lend hoặc borrow.")
            values = {
                "person": person,
                "debt_type": debt_type,
                "amount": str(_amount(arguments.get("amount"))),
                "status": "open",
            }
            return {"created": storage.add_record("debts", user_id, values)}
        if kind == "savings_goal":
            goal_name = title or _text(arguments.get("content"), "goal_name")
            amount = str(_amount(arguments.get("amount")))
            return _confirmation(
                "savings_create",
                {"goal_name": goal_name, "title": goal_name, "target_amount": amount},
                f"Xác nhận tạo mục tiêu tiết kiệm “{goal_name}” với đích {amount}?",
            )
        if kind == "reminder":
            due_date = _deadline(arguments.get("due_date"))
            if not due_date:
                raise ValueError("Nhắc nhở cần ngày đến hạn cụ thể.")
            values = {"title": title or "Nhắc nhở", "due_date": due_date}
            return {"created": storage.add_record("reminders", user_id, values)}
        if kind == "plan":
            values = {"title": title or _text(arguments.get("content"), "title")}
            if arguments.get("amount") is not None:
                values["budget"] = str(_amount(arguments["amount"]))
            return {"created": storage.add_record("plans", user_id, values)}
        if kind == "memory":
            content = _text(arguments.get("content"), "content", maximum=1000)
            return {"created": storage.add_record("user_memories", user_id, {"content": content})}
        raise ValueError("Loại bản ghi không được hỗ trợ.")

    if name == "update_record":
        collection = arguments.get("collection")
        if not isinstance(collection, str):
            raise ValueError("Loại dữ liệu không hợp lệ.")
        record_id = _text(arguments.get("record_id"), "record_id", maximum=100)
        allowed_fields = {
            "budgets": {"title", "category", "limit_amount", "spent_amount", "alert_threshold", "status"},
            "debts": {"person", "debt_type", "amount", "status", "note"},
            "savings_goals": {"title", "target_amount", "current_amount", "monthly_contribution", "status"},
            "reminders": {"title", "bill_name", "due_date", "recurrence", "note", "status"},
            "plans": {"title", "kind", "budget", "status", "description"},
            "work_sessions": {"title", "duration_minutes", "note"},
            "savings_contributions": {"title", "amount", "note"},
            "user_memories": {"content"},
        }
        fields = allowed_fields.get(collection)
        if fields is None:
            raise ValueError("Loại dữ liệu không được hỗ trợ.")
        record = storage.get_record(collection, user_id, record_id)
        if record is None:
            raise ValueError("Không tìm thấy bản ghi thuộc tài khoản hiện tại.")
        updates = arguments.get("updates")
        if not isinstance(updates, dict) or not updates:
            raise ValueError("Cần cung cấp trường cần cập nhật.")
        if set(updates) - fields:
            raise ValueError("Bản ghi chứa trường không được phép cập nhật.")
        normalized: dict[str, Any] = {}
        for field, value in updates.items():
            if field in {"amount", "limit_amount", "spent_amount", "alert_threshold", "target_amount", "monthly_contribution", "budget"}:
                normalized[field] = str(_amount(value))
            elif field == "current_amount":
                try:
                    amount = Decimal(str(value))
                except (InvalidOperation, ValueError):
                    raise ValueError("Số dư mục tiêu không hợp lệ.") from None
                if not amount.is_finite() or amount < 0:
                    raise ValueError("Số dư mục tiêu không thể âm.")
                normalized[field] = str(amount)
            elif field == "duration_minutes":
                if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                    raise ValueError("Thời lượng phải là số phút dương.")
                normalized[field] = value
            elif field == "debt_type" and value not in {"lend", "borrow"}:
                raise ValueError("Loại nợ không hợp lệ.")
            elif field == "status" and value not in {"active", "open", "closed", "completed", "cancelled", "draft"}:
                raise ValueError("Trạng thái bản ghi không hợp lệ.")
            elif field in {"due_date"}:
                normalized[field] = _deadline(value)
            else:
                normalized[field] = _text(value, field, maximum=1000 if field == "content" else 200)
        return {"updated": storage.update_record(collection, user_id, record_id, normalized)}

    if name == "record_debt_repayment":
        person = _text(arguments.get("person"), "person", maximum=100)
        debt_type = arguments.get("debt_type")
        if debt_type not in {"lend", "borrow"}:
            raise ValueError("Loại nợ không hợp lệ.")
        result = storage.repay_debt(user_id, person, debt_type, _amount(arguments.get("amount")))
        if result is None:
            raise ValueError("Không tìm thấy duy nhất một khoản nợ đang mở phù hợp.")
        if result.get("error") == "insufficient_funds":
            raise ValueError(f"Số dư {result['balance']} không đủ; khoản nợ chưa thay đổi.")
        if result.get("error"):
            raise ValueError("Số tiền trả vượt dư nợ còn lại; khoản nợ chưa thay đổi.")
        return {"repayment": result["repayment"], "debt": result["debt"]}

    if name == "request_delete":
        kind = arguments.get("kind")
        if not isinstance(kind, str):
            raise ValueError("Loại dữ liệu không hợp lệ.")
        record_id = _text(arguments.get("record_id"), "record_id", maximum=100)
        if kind == "task":
            task = next(
                (row for row in storage.list_tasks(user_id, status="all") if row["id"] == record_id),
                None,
            )
            if task is None:
                raise ValueError("Không tìm thấy công việc thuộc tài khoản hiện tại.")
            return _confirmation(
                "task_delete",
                {"task_id": record_id},
                f"Xác nhận xóa công việc “{task['title']}”?",
            )
        if kind == "event":
            event = next(
                (
                    row for row in storage.list_tasks(user_id, status="all")
                    if row["id"] == record_id and row.get("is_event") is True
                ),
                None,
            )
            if event is None:
                raise ValueError("Không tìm thấy sự kiện thuộc tài khoản hiện tại.")
            return _confirmation(
                "event_delete",
                {"task_id": record_id},
                f"Xác nhận xóa sự kiện “{event['title']}”?",
            )
        actions = {
            "transaction": ("transaction_delete", "transactions"),
            "budget": ("budget_delete", "budgets"),
            "debt": ("debt_delete", "debts"),
            "debt_repayment": ("debt_repayment_delete", "debt_repayments"),
            "savings_goal": ("savings_delete", "savings_goals"),
            "savings_contribution": ("savings_contribution_delete", "savings_contributions"),
            "budget_alert": ("budget_alert_delete", "budget_alerts"),
            "plan": ("plan_delete", "plans"),
            "work_session": ("work_session_delete", "work_sessions"),
            "reminder": ("reminder_delete", "reminders"),
        }
        action_collection = actions.get(kind)
        if action_collection is None:
            raise ValueError("Loại dữ liệu này chưa hỗ trợ xóa qua trợ lý.")
        action, collection = action_collection
        record = (
            storage.get_transaction(user_id, record_id)
            if collection == "transactions"
            else storage.get_record(collection, user_id, record_id)
        )
        if record is None:
            raise ValueError("Không tìm thấy bản ghi thuộc tài khoản hiện tại.")
        payload = (
            {"transaction_id": record_id}
            if collection == "transactions"
            else {"record_id": record_id}
        )
        title = record.get("description") or record.get("title") or record.get("bill_name") or record_id
        return _confirmation(action, payload, f"Xác nhận xóa “{title}”?")

    if name == "transfer_money":
        amount = str(_amount(arguments.get("amount")))
        source = _text(arguments.get("from_account"), "from_account", maximum=100)
        destination = _text(arguments.get("to_account"), "to_account", maximum=100)
        if source == destination:
            raise ValueError("Tài khoản nguồn và đích phải khác nhau.")
        return _confirmation(
            "transfer",
            {"amount": amount, "from_account": source, "to_account": destination},
            f"Xác nhận chuyển {amount} từ {source} sang {destination}?",
        )

    raise ValueError(f"Unknown database tool: {name}")
