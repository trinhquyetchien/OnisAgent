# Kiến trúc hiện tại

## Các thành phần

```mermaid
flowchart LR
    U[Flutter UI] -->|REST JSON + Bearer token| F[FastAPI]
    U -->|STT/TTS trên thiết bị| V[Giọng nói]
    F --> A[Auth router]
    F --> C[Kev + slot parser + SessionManager]
    C --> D[Handler xác định / Decimal tools]
    C --> O[Ollama cục bộ]
    A --> P[(PostgreSQL)]
    D --> P
    C --> R[(Redis: context tạm thời)]
```

`src/main.py` khai báo route nghiệp vụ, health, classify và chat. `src/api_auth.py` khai báo route `/api/v1/auth/*`. `src/database/domain_storage.py` đọc/ghi giao dịch, công việc, record mở rộng và phê duyệt HITL. `src/models/*` định nghĩa bảng SQLAlchemy; Alembic áp schema. `src/engine/*` xử lý trạng thái phiên, kiểm tra slot và mẫu câu trả lời. `src/agents/ollama_client.py` gọi Ollama cho nhánh suy luận.

## Luồng gọi chat

1. Client gửi `POST /api/v1/chat` với `text`, `session_id`, có thể kèm `slots`, `response_mode`, `user_confirmed` và `idempotency_key`. Khi bật auth, user ID lấy từ access token, không lấy từ body.
2. Backend kiểm tra checkpoint Kev, xác thực người dùng, đọc lịch sử phiên và ghi lời nhắn user vào Redis.
3. Văn bản được chuẩn hóa, Kev trả intent và confidence. Một số quy tắc nhận diện câu hỏi việc hôm nay, kế hoạch và tóm tắt có thể điều chỉnh intent. Ngưỡng `0.50` hoặc intent suy luận chọn `REASONING_PATH`; còn lại là `FAST_PATH`.
4. Parser trích slot, merge với `slots` client và slot chờ trong phiên. `SessionManager` cùng `SlotValidator` trả `FAILED`, `NEED_CLARIFICATION`, `BLOCKED` hoặc sẵn sàng thực thi. `NEED_CLARIFICATION` trong Fast Path trả câu hỏi và `quick_replies`.
5. Các intent nhạy cảm được chặn để xác nhận. Fast Path dùng handler xác định để truy vấn, ghi dữ liệu hoặc tính bằng `Decimal`. Reasoning Path dùng Ollama với ngữ cảnh giới hạn; một số intent lập kế hoạch cũng lưu record trạng thái draft/pending theo code.
6. Backend ghi câu trả lời vào Redis và trả `ChatResponse`. Flutter hiển thị văn bản, trạng thái, intent và các lựa chọn nhanh; voice mode đọc câu trả lời bằng TTS ở client.

## Dữ liệu và an toàn

- PostgreSQL là nguồn dữ liệu nghiệp vụ. Bảng `domain_records` chứa khoản nợ, quỹ tiết kiệm, ngân sách, nhắc việc, kế hoạch và lịch sử chỉnh sửa theo `collection`.
- Redis giữ lịch sử ngắn và slot chờ theo user/session với TTL mặc định 1800 giây. Backend yêu cầu kết nối Redis khi khởi động. Lịch sử chat không được ghi bền vững trong PostgreSQL.
- JWT access token được kiểm tra ở route nghiệp vụ. Auth router quản lý refresh session và OTP trong PostgreSQL.
- `DELETE /tasks/{id}` chỉ báo `BLOCKED`; `/hitl/approve` nhận action và idempotency key. Xem [API](api.md) cho từng loại thao tác.
- Health check truy vấn các bảng cốt lõi; migration chạy riêng qua Alembic, startup không tạo bảng.

## Điều chưa hiện thực theo sơ đồ cũ

ADR và tài liệu `backend/end_to_end_flow.md` mô tả thêm Bedrock/Strands, DynamoDB/S3, WebSocket và các độ trễ mục tiêu. Luồng ứng dụng chính hiện dùng Ollama, PostgreSQL và HTTP JSON. [Voice chat architecture](backend/voice-chat-architecture.md) còn đề xuất bảng `chat_messages`; migration hiện tại chưa tạo bảng đó.
