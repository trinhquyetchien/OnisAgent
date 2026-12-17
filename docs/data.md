# Lưu trữ và migration

## PostgreSQL

Alembic có hai revision: `0001_authentication` tạo `users`, `auth_identities`, `auth_sessions`, `email_verification_tokens`, `password_reset_tokens`; `0002_domain_storage` tạo `transactions`, `tasks`, `domain_records`, `hitl_approvals`. Head của mã nguồn là `0002_domain_storage`; trạng thái đã áp dụng ở một database cụ thể phải kiểm tra bằng `alembic current`.

| Bảng | Khóa/chức năng | Lưu ý |
|---|---|---|
| `transactions` | ID chuỗi, `user_id`, amount `NUMERIC(20,4)`, type, description, category, account, timestamps | Index theo user và thời gian tạo |
| `tasks` | ID chuỗi, `user_id`, status, title, `values JSON`, timestamps | Index theo user và status |
| `domain_records` | ID chuỗi, `user_id`, collection, `values JSON`, timestamps | Dùng cho debts, savings_goals, budgets, reminders, plans, correction_history |
| `hitl_approvals` | ID chuỗi, `user_id`, `idempotency_key`, `action JSON`, `approved_at` | Unique `(user_id, idempotency_key)` |

Bốn bảng nghiệp vụ lưu `user_id` dạng chuỗi và **không có foreign key** đến `users.id`. Các bảng auth con có FK UUID đến `users.id` với `ON DELETE CASCADE`. Điều này ảnh hưởng đến cách dọn dữ liệu khi xóa user; không giả định cascade cho bảng nghiệp vụ. Xem [schema từng cột](backend/database/schema.md), [ERD](backend/database/erd.md), [constraints](backend/database/constraints-and-indexes.md) và [relationships](backend/database/relationships.md).

## Redis và dữ liệu khác

`SessionManager` giữ tối đa sáu tin nhắn gần nhất và trạng thái slot theo cặp user/session trong Redis; TTL mặc định 1800 giây, đổi bằng `REDIS_SESSION_TTL_SECONDS`. Mất Redis làm startup lỗi; mất phiên không xóa dữ liệu nghiệp vụ. `backend/data/` là dữ liệu huấn luyện/đánh giá, không phải nơi lưu giao dịch của ứng dụng. Checkpoint Kev ở `backend/models/checkpoints/kev/`.

## Quy trình schema

Mô hình SQLAlchemy ở `backend/src/models/`; revision ở `backend/alembic/versions/`. Sau khi sửa schema, tạo/review migration, thử trên PostgreSQL tách biệt và đồng bộ tài liệu. Startup chỉ kiểm tra sự tồn tại bảng, không chạy `create_all()`. `run.sh` chạy `alembic upgrade head` trước khi mở backend. Xem [hướng dẫn migration chi tiết](backend/development/database-migration-guide.md) và [lịch sử](backend/database/migration-history.md).
