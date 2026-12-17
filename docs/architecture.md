# Kiến trúc hiện tại

```mermaid
flowchart LR
    UI[Flutter UI] -->|HTTP JSON + Bearer token| API[FastAPI]
    UI -->|STT/TTS của thiết bị| Voice[Giọng nói]
    API --> Auth[Xác thực]
    API --> Kev[Kev advisory prediction]
    Kev --> Ollama[Ollama tool agent]
    Ollama --> Handler[Schema tools + user scoped DB]
    Auth --> DB[(PostgreSQL)]
    Handler --> DB
    Ollama --> Redis[(Redis context)]
```

`backend/src/main.py` chứa route nghiệp vụ, health, classify và chat; `api_auth.py` chứa route tài khoản. `domain_storage.py` truy cập dữ liệu theo user, `engine/` làm rõ slot và thực thi intent, `agents/` xử lý RAG/Ollama. Flutter dùng `AppDataService`/`ApiService` cho dữ liệu và `ApiAuthService` cho phiên đăng nhập. `mock_data_service.dart` và `ai_agent_engine.dart` phục vụ mock hoặc logic cục bộ, không phải nguồn dữ liệu chính của màn hình nghiệp vụ.

## Luồng chat

1. Client gửi transcript hoặc text tới `POST /api/v1/chat`. Backend lấy user từ Bearer token khi bật xác thực, không tin `user_id` trong body.
2. Kev dự đoán intent tham khảo. Ollama tool-agent nhận toàn câu, lịch sử ngắn và slot tường minh từ body, sau đó chọn tool có schema và tham số. Không dùng regex để quyết định intent hoặc trích slot trong luồng chat.
3. Agent hỏi lại khi thiếu thông tin; thao tác cần duyệt trả `BLOCKED`; tool thành công trả `READY`; lỗi xử lý trả `FAILED`. Kev confidence không quyết định định tuyến. Nhãn và route không chứng minh hành động đã được thực hiện.
4. Handler ghi/đọc PostgreSQL hoặc tính tiền bằng `Decimal`. Luồng HITL nhận `action`, `payload`, `idempotency_key` tại `/api/v1/hitl/approve`; key chỉ được thực thi một lần cho mỗi user. Một số endpoint CRUD vẫn ghi/xóa trực tiếp, nên client phải tuân theo hợp đồng của từng route.
5. Backend trả văn bản; Flutter đọc bằng TTS khi ở voice mode. Không có upload audio hoặc lưu bền vững lịch sử chat.

PostgreSQL cần migration Alembic trước khi API phục vụ. Redis bắt buộc lúc startup. Checkpoint Kev chỉ cần cho classify; Ollama cần cho chat. Giá thị trường, tỷ giá, lịch và email bên ngoài chưa được tích hợp. Xem [API](api.md), [dữ liệu](data.md) và [AI](ai.md) để biết chi tiết.

## Quyết định thiết kế còn áp dụng

- Tính tiền bằng `Decimal` ở backend để tránh sai số nhị phân của `float`; giao dịch lưu `NUMERIC(20,4)`.
- Dữ liệu nghiệp vụ và xác thực lưu PostgreSQL; Redis chỉ giữ ngữ cảnh phiên có TTL. Schema thay đổi bằng Alembic, tách khỏi startup.
- Mọi câu chat được Ollama tool-agent diễn giải; Kev chỉ cung cấp dự đoán diagnostics. Tool allowlist giới hạn dữ liệu theo user. Thiếu thông tin hoặc chiều khoản nợ chưa rõ thì hỏi lại thay vì tự đoán.
- Thao tác cần xác nhận dùng HITL với idempotency key để tránh thực thi lặp. Danh sách action nằm trong [API](api.md).
- STT/TTS chạy ở thiết bị hoặc trình duyệt; backend chỉ nhận transcript và trả văn bản. Khả năng nhận dạng phụ thuộc nền tảng và quyền micro.
