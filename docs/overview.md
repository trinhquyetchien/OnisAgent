# Tổng quan dự án

OnisAgent hỗ trợ theo dõi giao dịch, công việc, deadline, mục tiêu tiết kiệm, khoản nợ và trò chuyện với trợ lý tiếng Việt. Một repository chứa ứng dụng Flutter (`app/`) và API FastAPI (`backend/`). Đây là mã ứng dụng đang phát triển; tính năng và mức hoàn thiện cần được hiểu theo đường đi thực tế của mã, không suy từ các ADR hoặc catalog ý tưởng.

## Chức năng hiện có

- Tài khoản email/mật khẩu với OTP xác thực email, đặt lại mật khẩu, refresh token và đăng nhập Google ID token. SMTP cần được cấu hình; Compose dùng Mailpit để xem OTP cục bộ.
- API CRUD giao dịch và công việc, API đọc/tạo mục tiêu tiết kiệm và khoản nợ. Tất cả route dữ liệu yêu cầu access token theo cấu hình mặc định `AUTH_REQUIRED=true`.
- Giao diện Flutter cho tổng quan, tài chính, công việc, deadline, trợ lý và xác thực. Các màn hình nghiệp vụ lấy dữ liệu qua `AppDataService` và `ApiService`.
- Trợ lý dùng checkpoint Kev để phân loại intent, bộ trích slot quy tắc, `SlotValidator` và `SessionManager` để hỏi làm rõ. Một số intent tính toán hoặc ghi dữ liệu bằng handler xác định; nhánh suy luận dùng Ollama cục bộ.
- STT tiếng Việt và TTS qua plugin Flutter trên nền tảng hỗ trợ. Backend nhận transcript và trả văn bản, không nhận tệp âm thanh.

## Phạm vi và giới hạn

- Dữ liệu nghiệp vụ lưu ở PostgreSQL. Redis chỉ giữ hội thoại ngắn và slot đang hỏi; không có bảng `chat_messages` trong migration hiện tại.
- `POST /api/v1/chat` cần checkpoint Kev. Nếu thiếu model, endpoint trả 503. Ollama cần tải model riêng để nhánh suy luận trả lời được.
- Endpoint `DELETE /api/v1/tasks/{id}` trả `BLOCKED`; xóa thực tế qua `POST /api/v1/hitl/approve` với `task_delete`. Các luồng HITL khác có quy tắc riêng; không suy ra rằng mọi endpoint ghi đều yêu cầu xác nhận.
- Các mô tả DynamoDB/S3, Bedrock/Strands, WebSocket, thống kê độ trễ và độ chính xác trong ADR/tài liệu cũ là thiết kế hoặc nhận định lịch sử, không phải cam kết của bản chạy hiện tại.
- `app/lib/services/mock_data_service.dart` và `ai_agent_engine.dart` là mã hỗ trợ mock/logic cục bộ; luồng màn hình chính dùng API backend. Kiểm tra nơi gọi trước khi thay đổi chúng.

## Cấu trúc

```text
OnisAgent/
├── app/                 Flutter UI, services và test
├── backend/
│   ├── src/             FastAPI, auth, agent, engine, model, storage, tools
│   ├── alembic/         Migration PostgreSQL
│   ├── models/          Checkpoint Kev
│   └── tests/           Pytest
├── docs/                Tài liệu hiện trạng, tham khảo và ADR
└── run.sh               Khởi chạy stack cục bộ
```

Xem [kiến trúc](architecture.md), [API](api.md), [dữ liệu](data.md) và [Flutter](flutter.md) cho luồng cụ thể.

## Nhóm phát triển

Dự án do nhóm sinh viên Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn (VKU), Đại học Đà Nẵng, phát triển cho Da Nang AI4Life. Tài liệu gốc ghi nhận Trịnh Quyết Chiến phụ trách lõi AI/backend và Hứa Huỳnh Anh phụ trách ứng dụng Flutter. Phần mô tả trách nhiệm lịch sử có nhắc một số công nghệ đề xuất chưa thuộc luồng chạy hiện tại; xem các mục phạm vi ở trên.
