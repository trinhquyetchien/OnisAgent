# OnisAgent backend

API FastAPI nằm trong `src/main.py` và `src/api_auth.py`. Dữ liệu người dùng lưu ở PostgreSQL; Redis giữ ngữ cảnh chat ngắn hạn; Kev phân loại intent; Ollama tạo phản hồi cho luồng suy luận.

Chạy từ gốc repository bằng `./run.sh --backend-only` sau khi tạo và cấu hình `backend/.env`. Cách chạy khác, migration và kiểm thử được mô tả trong [hướng dẫn bắt đầu](../docs/getting-started.md) và [tài liệu phát triển](../docs/development.md).

Tài liệu chi tiết đã được gom vào [`../docs/`](../docs/README.md): [API](../docs/api.md), [kiến trúc](../docs/architecture.md), [dữ liệu](../docs/data.md), [tích hợp AI](../docs/backend/ai-integration.md), [xác thực](../docs/backend/architecture/authentication.md).
