# Kiến trúc Backend OnisAgent

## Thành phần

- **API / Router:** FastAPI, version `/api/v1`, validation Pydantic.
- **Service:** xử lý phiên hội thoại, intent, slot và human-in-the-loop.
- **Repository:** PostgreSQL qua SQLAlchemy cho dữ liệu xác thực, tài chính và công việc.
- **AI Engine:** pipeline Kev cho Fast Path, Ollama cho Reasoning Path.
- **Tools:** Decimal calculators cho khoản vay và chia hóa đơn.

## Luồng xử lý

1. `/api/v1/intent/classify` chạy Kev inference.
2. `/api/v1/chat` tiếp nhận hội thoại, trích slot, quản lý clarification.
3. Intent đơn giản chạy Fast Path; intent phức tạp chuyển Reasoning Path.
4. Hành động tài chính nhạy cảm hoặc xóa dữ liệu phải ở trạng thái `BLOCKED` và được xác nhận qua HITL.
5. Dữ liệu persistent chỉ ghi qua repository theo `user_id`.

## Cấu trúc dữ liệu

`users`, `auth_sessions`, `transactions`, `tasks`, `domain_records`, `hitl_approvals`.

`domain_records` chứa các collection `debts`, `budgets`, `savings_goals`,
`reminders`, `plans` và `correction_history`. Redis giữ ngữ cảnh hội thoại ngắn hạn.
Xem [PostgreSQL schema](database/schema.md).

## Quản lý cấu hình

Cấu hình môi trường nằm trong `.env`; không hardcode credential trong source.
