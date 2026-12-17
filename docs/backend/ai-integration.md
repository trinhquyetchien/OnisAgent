# AI Integration

## Kev Fast Path

Checkpoint: `backend/models/checkpoints/kev/kev_intent_model.joblib`.

- Load một lần trong application lifespan.
- Classify intent và confidence.
- Trích slot bằng preprocessing nhất quán với catalog.
- Sử dụng deterministic Decimal calculator cho nghiệp vụ tài chính.

## Reasoning Path

Reasoning Path dùng Ollama qua `OLLAMA_BASE_URL` và `OLLAMA_MODEL`, gọi API
`POST /api/chat`. Ollama không thay thế model Kev và không được phép thực hiện
phép tính tài chính bằng LLM.

### Ollama local setup

- Mô hình mặc định: `qwen2.5:3b`.
- Docker Compose pin Ollama `0.40.19`; máy chủ cài riêng nên dùng `0.40.19` trở
  lên. Đây là runtime version được kiểm tra khi triển khai tích hợp; API chat
  dùng request không streaming.
- Khi chạy backend trực tiếp trên máy, cài Ollama, chạy `ollama serve`, sau đó:

```powershell
ollama pull qwen2.5:3b
```

Giữ `OLLAMA_BASE_URL=http://127.0.0.1:11434` và
`OLLAMA_MODEL=qwen2.5:3b` trong `backend/.env`. Timeout inference mặc định là
60 giây (`OLLAMA_TIMEOUT_SECONDS`); có thể tăng nếu CPU chạy model chậm.

Với Docker Compose, backend kết nối qua tên service `ollama` và volume
`ollama_data` lưu model. Sau khi tạo `backend/.env` từ `.env.example`:

```powershell
docker compose up -d db ollama
docker compose exec ollama ollama pull qwen2.5:3b
docker compose up -d --build backend
```

Ollama chỉ chạy cục bộ; không expose cổng ra mạng LAN. Có thể kiểm tra service
và model bằng `docker compose exec ollama ollama list`.

## Voice chat

Flutter dùng `speech_to_text 7.4.0` để chuyển giọng nói tiếng Việt (`vi_VN`)
thành transcript qua Web Speech API / dịch vụ nhận dạng của hệ điều hành; dùng
`flutter_tts 4.2.5` để đọc phản hồi bằng bộ tổng hợp giọng nói có sẵn trên thiết
bị/trình duyệt. Đây là lựa chọn client-side theo ADR-0005, không cài Whisper,
Edge-TTS hay AWS Polly và không gửi audio lên API OnisAgent.

Transcript voice gọi cùng `POST /api/v1/chat` như tin nhắn nhập tay, với
`response_mode: "voice"`. Backend giữ nguyên Fast Path; nếu đi Reasoning Path,
Ollama được hướng dẫn sinh lời thoại gọn, còn client chỉ đọc tối đa hai câu.
`response_mode` mặc định là `"text"` để giữ tương thích với client cũ.

Click mic bắt đầu/dừng nhận diện; nhấn giữ mic để Push-to-Talk. Khi browser/
thiết bị không hỗ trợ, người dùng từ chối quyền micro hoặc TTS không hoạt động,
ứng dụng báo lỗi và vẫn giữ ô nhập text. Nhận diện trên trình duyệt/OS có thể
được xử lý bởi nhà cung cấp nền tảng; chỉ transcript được gửi tới backend.
Web cần HTTPS hoặc localhost và browser có hỗ trợ Web Speech API. Windows
recognition còn ở trạng thái experimental trong plugin. Linux hiện không có
plugin voice, nên dùng text chat trên nền tảng này.

## Guardrails

- Thiếu slot: `NEED_CLARIFICATION`.
- Thao tác nhạy cảm: `BLOCKED`.
- Loan, savings, transfer chỉ ghi sau xác nhận người dùng.
- Xóa task hàng loạt hoặc task phá hủy yêu cầu HITL approval.

## Text/voice normalization and session design

See [`voice-chat-architecture.md`](voice-chat-architecture.md) for the shared
intent-first text/voice pipeline, Vietnamese STT normalization examples,
bounded Qwen context, JSON extraction contracts, and proposed PostgreSQL/Redis
schemas. Redis is active for ephemeral chat context and slot filling; PostgreSQL
chat-history persistence remains a future adapter. Kev and validated backend
handlers remain authoritative.
