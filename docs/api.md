# API hiện tại

Base URL cục bộ: `http://127.0.0.1:8000`. Các route nghiệp vụ ở `/api/v1`. Swagger tại `/docs` và OpenAPI JSON tại `/openapi.json` là nguồn hợp đồng chi tiết theo phiên bản đang chạy. Route dữ liệu, classify và chat yêu cầu `Authorization: Bearer <access_token>` khi `AUTH_REQUIRED=true` (mặc định).

## Xác thực

| Method | Route | Chức năng |
|---|---|---|
| POST | `/api/v1/auth/register` | Đăng ký, gửi OTP email; HTTP 201 |
| POST | `/api/v1/auth/login` | Đăng nhập email/mật khẩu |
| POST | `/api/v1/auth/google` | Xác minh Google ID token |
| POST | `/api/v1/auth/refresh` | Đổi refresh token lấy cặp token mới |
| POST | `/api/v1/auth/logout`, `/logout-all` | Thu hồi session hiện tại hoặc tất cả |
| GET | `/api/v1/auth/me` | Người dùng hiện tại |
| POST | `/api/v1/auth/verify-email`, `/resend-verification` | Xác minh/gửi lại OTP |
| POST | `/api/v1/auth/forgot-password`, `/verify-reset-token`, `/reset-password` | Khôi phục mật khẩu |
| POST | `/api/v1/auth/change-password` | Đổi mật khẩu khi đã đăng nhập |

Ví dụ đăng nhập: `{"email":"user@example.com","password":"StrongPass123!"}`. Response gồm `user`, `access_token`, `refresh_token`, `token_type`. Access token mặc định sống 15 phút; refresh token mặc định 30 ngày. OTP cần SMTP; Compose gửi đến Mailpit. Xem [chi tiết xác thực](backend/api/authentication.md).

## Sức khỏe và trợ lý

| Method | Route | Body / kết quả |
|---|---|---|
| GET | `/`, `/health`, `/api/v1/health` | Thông tin dịch vụ; health kiểm tra PostgreSQL và báo trạng thái model |
| POST | `/api/v1/intent/classify` | `{"text":"..."}` → intent, confidence, route, latency, raw_slots |
| POST | `/api/v1/chat` | `ChatRequest` → `ChatResponse` |

Ví dụ chat:

```json
{
  "session_id": "conversation-1",
  "text": "Hôm nay tôi có việc gì?",
  "response_mode": "text"
}
```

`ChatRequest` còn nhận `slots` (object), `user_confirmed` (boolean, mặc định false), `idempotency_key` (string) và `user_id` cho chế độ không xác thực. `response_mode` nhận `text` hoặc `voice`; voice chỉ thay cách tạo câu trả lời, không gửi audio. `ChatResponse` có `session_id`, `intent`, `confidence`, `route`, `status`, `message`, `reply`, `quick_replies`, `slots`, `data`, `requires_hitl`, `latency_ms`. Trạng thái gồm `READY`, `NEED_CLARIFICATION`, `BLOCKED`, `FAILED`. Khi thiếu Kev checkpoint, classify/chat trả 503.

## Nghiệp vụ

| Method | Route | Ghi chú |
|---|---|---|
| GET, POST | `/api/v1/transactions` | Danh sách, tạo giao dịch; POST cần `amount > 0`, `type` income/expense/transfer, `description` |
| GET, PATCH, DELETE | `/api/v1/transactions/{transaction_id}` | Đọc, sửa, xóa giao dịch của user |
| POST | `/api/v1/transactions/corrections` | Ghi nhận sửa danh mục dự đoán và cập nhật giao dịch |
| GET, POST | `/api/v1/tasks` | Danh sách (`status_filter`), tạo task với `title` |
| PATCH, DELETE | `/api/v1/tasks/{task_id}` | Sửa task; DELETE trả `BLOCKED`, không xóa ngay |
| GET, POST | `/api/v1/savings-goals` | Danh sách/tạo record; POST body `{"values":{...}}` |
| GET, POST | `/api/v1/debts` | Danh sách/tạo record; POST body `{"values":{...}}` |
| POST | `/api/v1/hitl/approve` | Phê duyệt action với `idempotency_key`, `action`, `payload` |

`/hitl/approve` chấp nhận `task_delete`, `savings_create`, `loan_apply`, `transfer`, `balance_override`, `bulk_delete`. Idempotency key là duy nhất theo user. `DELETE /transactions/{id}` là xóa trực tiếp theo code hiện tại; các endpoint POST tạo savings/debt cũng ghi trực tiếp. Vì vậy client phải áp đúng luồng xác nhận của từng route thay vì giả định mọi thao tác nhạy cảm đều tự chặn.

Số tiền nhận bằng `Decimal` ở backend và lưu `NUMERIC(20,4)` trong PostgreSQL. Client nên gửi dạng chuỗi thập phân khi cần giữ độ chính xác. Response giao dịch được chuẩn hóa theo [storage](data.md). Chi tiết kiểu dữ liệu đọc từ Pydantic schema trong `backend/src/main.py` hoặc OpenAPI của bản chạy.
