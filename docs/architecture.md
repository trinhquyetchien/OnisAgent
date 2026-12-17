# Kiến trúc hiện tại

```mermaid
flowchart LR
    UI[Flutter UI] -->|HTTP JSON + Bearer token| API[FastAPI]
    UI -->|STT/TTS của thiết bị| Voice[Giọng nói]
    API --> Auth[Xác thực]
    API --> Kev[Kev + quy tắc intent]
    Kev --> Slots[Parser + validator + Redis session]
    Slots --> Handler[Handler và Decimal tools]
    Slots --> Ollama[Ollama cục bộ]
    Auth --> DB[(PostgreSQL)]
    Handler --> DB
    Slots --> Redis[(Redis tạm thời)]
```

`backend/src/main.py` chứa route nghiệp vụ, health, classify và chat; `api_auth.py` chứa route tài khoản. `domain_storage.py` truy cập dữ liệu theo user, `engine/` làm rõ slot và thực thi intent, `agents/` xử lý RAG/Ollama. Flutter dùng `AppDataService`/`ApiService` cho dữ liệu và `ApiAuthService` cho phiên đăng nhập. `mock_data_service.dart` và `ai_agent_engine.dart` phục vụ mock hoặc logic cục bộ, không phải nguồn dữ liệu chính của màn hình nghiệp vụ.

## Luồng chat

1. Client gửi transcript hoặc text tới `POST /api/v1/chat`. Backend lấy user từ Bearer token khi bật xác thực, không tin `user_id` trong body.
2. Kev phân loại, quy tắc có thể điều chỉnh intent; parser trích slot từ câu và body. Redis giữ lịch sử ngắn cùng slot đang hỏi theo user/session.
3. Thiếu slot trả `NEED_CLARIFICATION`; thao tác cần duyệt trả `BLOCKED`; handler thành công trả `READY`; lỗi xử lý trả `FAILED`. Confidence thấp có thể chuyển sang RAG, còn các intent suy luận dùng Ollama. Nhãn và route không chứng minh hành động đã được thực hiện.
4. Handler ghi/đọc PostgreSQL hoặc tính tiền bằng `Decimal`. Luồng HITL nhận `action`, `payload`, `idempotency_key` tại `/api/v1/hitl/approve`; key chỉ được thực thi một lần cho mỗi user. Một số endpoint CRUD vẫn ghi/xóa trực tiếp, nên client phải tuân theo hợp đồng của từng route.
5. Backend trả văn bản; Flutter đọc bằng TTS khi ở voice mode. Không có upload audio hoặc lưu bền vững lịch sử chat.

PostgreSQL cần migration Alembic trước khi API phục vụ. Redis bắt buộc lúc startup. Checkpoint Kev bắt buộc cho classify/chat; Ollama chỉ cần cho nhánh suy luận. Giá thị trường, tỷ giá, lịch và email bên ngoài chưa được tích hợp. Xem [API](api.md), [dữ liệu](data.md) và [AI](ai.md) để biết chi tiết.

## Quyết định thiết kế còn áp dụng

- Tính tiền bằng `Decimal` ở backend để tránh sai số nhị phân của `float`; giao dịch lưu `NUMERIC(20,4)`.
- Dữ liệu nghiệp vụ và xác thực lưu PostgreSQL; Redis chỉ giữ ngữ cảnh phiên có TTL. Schema thay đổi bằng Alembic, tách khỏi startup.
- Kev xử lý intent và slot trước khi gọi Ollama; handler xác định chịu trách nhiệm ghi dữ liệu. Thiếu thông tin thì hỏi lại thay vì tự đoán.
- Thao tác cần xác nhận dùng HITL với idempotency key để tránh thực thi lặp. Danh sách action nằm trong [API](api.md).
- STT/TTS chạy ở thiết bị hoặc trình duyệt; backend chỉ nhận transcript và trả văn bản. Khả năng nhận dạng phụ thuộc nền tảng và quyền micro.
