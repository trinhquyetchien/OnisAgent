# API hiện tại

Base URL cục bộ: `http://127.0.0.1:8000`; route nghiệp vụ bắt đầu bằng `/api/v1`. Swagger tại `/docs` và JSON schema tại `/openapi.json` mô tả kiểu dữ liệu chính xác của bản chạy. Route dữ liệu, classify và chat yêu cầu `Authorization: Bearer <access_token>` khi `AUTH_REQUIRED=true` (mặc định). User ID được lấy từ token.

## Xác thực

| Method | Route dưới `/api/v1/auth` | Chức năng |
|---|---|---|
| POST | `/register`, `/login`, `/google` | Đăng ký (201), đăng nhập mật khẩu hoặc xác minh Google ID token |
| POST | `/refresh`, `/logout`, `/logout-all` | Đổi cặp token, thu hồi một hoặc mọi refresh session |
| GET | `/me` | Tài khoản hiện tại |
| POST | `/verify-email`, `/resend-verification` | Xác minh email hoặc gửi OTP mới |
| POST | `/forgot-password`, `/verify-reset-token`, `/reset-password` | Khôi phục mật khẩu |
| POST | `/change-password` | Đổi mật khẩu khi đã đăng nhập |

Ví dụ `POST /login`: `{"email":"user@example.com","password":"StrongPass123!"}`. Response có `user`, `access_token`, `refresh_token`, `token_type`, `expires_in`. Access JWT mặc định 15 phút; refresh token mặc định 30 ngày, được lưu dạng hash ở server và đổi sau mỗi lần refresh. Dùng lại refresh token đã thu hồi sẽ thu hồi các session của user. Client lưu refresh token trong secure storage; access token ở bộ nhớ. OTP sáu chữ số gắn với email: xác minh email hết hạn sau 10 phút, đặt lại mật khẩu sau 30 phút. `verify-email` và `verify-reset-token` nhận `{"email":"...","token":"123456"}`. SMTP lỗi trả 503; đăng ký có thể đã tạo tài khoản, khi đó dùng `resend-verification`. Google ID token phải khớp `GOOGLE_WEB_CLIENT_ID`; tài khoản cùng email không tự liên kết với Google identity.

## Health và trợ lý

| Method | Route | Kết quả |
|---|---|---|
| GET | `/`, `/health`, `/api/v1/health` | Thông tin dịch vụ; health kiểm tra PostgreSQL và trạng thái checkpoint |
| POST | `/api/v1/intent/classify` | `{"text":"..."}` → intent, confidence, route, latency, raw_slots |
| POST | `/api/v1/chat` | Văn bản, trạng thái, slots, data và gợi ý trả lời |

Ví dụ chat:

```json
{"session_id":"conversation-1","text":"Hôm nay tôi có việc gì?","response_mode":"text"}
```

`ChatRequest` còn nhận `slots` (object), `user_confirmed` (boolean), `idempotency_key` (string) và `user_id` cho chế độ không xác thực. `response_mode` là `text` hoặc `voice`; voice vẫn gửi transcript, không gửi audio. `ChatResponse` có `session_id`, `intent`, `confidence`, `route`, `status`, `message`, `reply`, `quick_replies`, `slots`, `data`, `requires_hitl`, `latency_ms`. Chat dùng route `LLM_TOOL_PATH`; `intent` hiển thị tool do agent chọn (`tool.<name>`) hoặc `llm.response`, còn dự đoán Kev chỉ nằm trong `data.kev_prediction`/`data.kev_confidence`. Confidence chat bằng 0 vì Kev không chấm độ tin cậy cho lựa chọn tool. `/intent/classify` chỉ chạy Kev diagnostics và trả `ADVISORY_ONLY` cùng `raw_slots` rỗng. Thiếu checkpoint chỉ làm classify trả 503; chat cần Ollama sẵn có.

## Dữ liệu nghiệp vụ

| Method | Route | Ghi chú |
|---|---|---|
| GET, POST | `/api/v1/transactions` | Liệt kê/tạo giao dịch; POST yêu cầu `amount > 0`, type `income`, `expense` hoặc `transfer`, và description |
| GET, PATCH, DELETE | `/api/v1/transactions/{id}` | Đọc, sửa, xóa trực tiếp giao dịch thuộc user |
| POST | `/api/v1/transactions/corrections` | Ghi sửa nhãn danh mục và cập nhật giao dịch |
| GET, POST | `/api/v1/tasks` | Liệt kê (`status_filter`) hoặc tạo task |
| PATCH, DELETE | `/api/v1/tasks/{id}` | Sửa task; DELETE trả `BLOCKED`, không xóa ngay |
| GET, POST | `/api/v1/savings-goals`, `/api/v1/debts` | Liệt kê/tạo record; POST nhận `{"values":{...}}` |
| POST | `/api/v1/savings-goals/{id}/contributions` | Góp hoặc rút quỹ với `{"values":{"amount":"25000"}}`; số âm là rút, cập nhật số dư và lịch sử cùng lúc |
| POST | `/api/v1/debts/{id}/repayments` | Ghi trả nợ với `{"values":{"amount":"25000"}}`; cập nhật dư nợ và lịch sử cùng lúc |
| GET, POST | `/api/v1/records/{collection}` | Liệt kê/tạo record mở rộng |
| PATCH, DELETE | `/api/v1/records/{collection}/{id}` | Sửa/xóa record mở rộng thuộc user |
| POST | `/api/v1/hitl/approve` | Duyệt action bằng `idempotency_key`, `action`, `payload` |

`collection` được phép: `budgets`, `debts`, `debt_repayments`, `savings_goals`, `reminders`, `plans`, `work_sessions`, `savings_contributions`, `budget_alerts`, `user_memories`. Luồng xóa khoản góp và trả nợ điều chỉnh số dư liên quan; nếu lịch sử không nhất quán, API trả 409. Xóa khoản nợ hoặc mục tiêu tiết kiệm xóa cả lịch sử con tương ứng.

Để ghi khoản góp quỹ hoặc lần trả nợ mới, dùng hai route chuyên biệt ở trên thay vì `POST /records/{collection}`; chúng kiểm tra số dư và ghi hai bản ghi trong một giao dịch.

HITL hiện chấp nhận `task_delete`, `savings_create`, `loan_apply`, `transfer`, `transaction_delete`, `budget_delete`, `savings_delete`, `event_delete`, `reminder_delete`, `debt_delete`, `debt_repayment_delete`, `plan_delete`, `work_session_delete`, `savings_contribution_delete`, `budget_alert_delete`. Cùng key và user trả lại approval cũ, không thực thi lại. Chỉ dùng action/payload do bước đề xuất xác nhận tạo ra và kiểm tra `requires_hitl` trước khi gọi; các endpoint CRUD trực tiếp không tự đi qua HITL.

Số tiền dùng `Decimal` ở backend; `transactions.amount` lưu `NUMERIC(20,4)`. Client nên gửi chuỗi thập phân khi cần giữ chính xác. Xem [dữ liệu](data.md) và Pydantic schema trong `backend/src/main.py` cho từng trường.
