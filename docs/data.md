# Dữ liệu và migration

PostgreSQL là nguồn dữ liệu nghiệp vụ và xác thực; Redis chỉ giữ trạng thái hội thoại tạm thời. File JSONL trong `backend/data/` là dữ liệu huấn luyện/đánh giá, không phải nơi lưu giao dịch. SQLAlchemy model nằm ở `backend/src/models/`; hai Alembic revision trong `backend/alembic/versions/` là nguồn xác định schema.

## Schema PostgreSQL

| Revision | Bảng | Cột và ràng buộc chính |
|---|---|---|
| `0001_authentication` | `users` | `id UUID` PK, `email VARCHAR(254)` unique, `display_name VARCHAR(100)`, `avatar_url VARCHAR(2048)` nullable, `is_active`, `is_verified`, `created_at`, `updated_at` |
| `0001_authentication` | `auth_identities` | `id UUID` PK, `user_id UUID` FK, `provider VARCHAR(32)`, `provider_subject VARCHAR(255)`, `password_hash VARCHAR(255)` nullable, `created_at`; unique `(provider, provider_subject)` |
| `0001_authentication` | `auth_sessions` | `id UUID` PK, `user_id UUID` FK, `refresh_token_hash VARCHAR(64)` unique, `expires_at`, `revoked_at` nullable, `created_at`, `last_used_at` |
| `0001_authentication` | `email_verification_tokens`, `password_reset_tokens` | Mỗi bảng có `id UUID` PK, `user_id UUID` FK, `token_hash VARCHAR(64)` unique, `expires_at`, `used_at` nullable |
| `0002_domain_storage` | `transactions` | `id VARCHAR(64)` PK, `user_id VARCHAR(64)`, `amount NUMERIC(20,4)`, `type`, `description`, `category`, `account`, `created_at`, `updated_at` nullable |
| `0002_domain_storage` | `tasks` | `id VARCHAR(64)` PK, `user_id`, `status`, `title`, `values JSON`, `created_at`, `updated_at` nullable |
| `0002_domain_storage` | `domain_records` | `id VARCHAR(64)` PK, `user_id`, `collection`, `values JSON`, `created_at`, `updated_at` nullable |
| `0002_domain_storage` | `hitl_approvals` | `id VARCHAR(64)` PK, `user_id`, `idempotency_key`, `action JSON`, `approved_at`; unique `(user_id, idempotency_key)` |

Các bảng auth con có FK `user_id → users.id` với `ON DELETE CASCADE`; identities và sessions còn có ORM `delete-orphan`. Bốn bảng nghiệp vụ dùng `user_id` dạng chuỗi **không có FK** tới `users`; xóa user không tự dọn dữ liệu nghiệp vụ. Các timestamp tạo/duyệt dùng server default `now()`; ID UUID và mặc định boolean ở model là mặc định phía SQLAlchemy. Chưa có check constraint. `domain_records.values` chứa khoản nợ, mục tiêu tiết kiệm, ngân sách, nhắc việc, kế hoạch, phiên làm việc, khoản góp, cảnh báo và các record mở rộng; quan hệ trong JSON được quản lý ở storage, không phải FK. Xóa khoản nợ/mục tiêu tiết kiệm qua storage dọn các record lịch sử con.

Index tra cứu chính: `users.email` unique; `(auth_identities.user_id, provider)`; `(transactions.user_id, created_at)`; `(tasks.user_id, status)`; `(domain_records.user_id, collection)`; `(hitl_approvals.user_id, idempotency_key)` unique. `auth_sessions.refresh_token_hash` và hai bảng OTP có token hash unique. Cột `user_id`, `amount` và các cột khóa không nullable. Muốn biết độ dài/nullable của cột ít dùng, xem trực tiếp hai model và migration.

## Redis và checkpoint

`SessionManager` giữ tối đa sáu tin gần nhất cùng slot chờ theo cặp user/session, TTL mặc định 1800 giây (`REDIS_SESSION_TTL_SECONDS`). Backend kiểm tra kết nối Redis lúc startup; Redis mất dữ liệu phiên không xóa giao dịch hoặc task. Không có bảng PostgreSQL lưu lịch sử chat. Checkpoint Kev ở `backend/models/checkpoints/kev/`; chọn bằng `KEV_MODEL_PATH`, xem [AI](ai.md).

## Thay đổi schema

1. Sửa model SQLAlchemy, rồi tạo Alembic revision chỉ khi schema thực sự đổi. `alembic revision --autogenerate` là bản nháp: soát `upgrade()`/`downgrade()`, kiểu dữ liệu, nullable, FK, index, unique và tác động lên dữ liệu.
2. Dùng PostgreSQL **riêng cho kiểm thử**; đặt `DATABASE_URL` tới database đó, chạy `alembic upgrade head`, `alembic current`, `alembic heads`, `alembic check`. Kiểm tra schema và dữ liệu mẫu. Chỉ thử downgrade trên database có thể bỏ.
3. Đồng bộ trang này và [API](api.md) nếu hợp đồng thay đổi, rồi áp migration đã kiểm tra. Với Compose: `cd backend && docker compose run --rm backend alembic upgrade head`. `run.sh` thực hiện bước này trước khi khởi động backend; startup API chỉ kiểm tra bảng, không chạy `create_all()`.

Head trong repository là `0002_domain_storage`; trạng thái của từng database phải kiểm tra bằng `alembic current`. Test SQLite tách biệt không thay cho kiểm chứng migration trên PostgreSQL. Cả hai revision đều có downgrade xóa bảng và dữ liệu, nên không dùng trên database cần giữ dữ liệu.
