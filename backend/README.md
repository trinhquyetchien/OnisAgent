# OnisAgent backend

API FastAPI nằm trong `src/main.py` và `src/api_auth.py`. Dữ liệu người dùng lưu ở PostgreSQL; Redis giữ ngữ cảnh chat ngắn hạn; Kev chọn intent khi confidence từ 0,75; dưới ngưỡng Ollama chọn intent. Ollama trích tham số JSON trước khi validator và handler xử lý.

Chạy từ gốc repository bằng `./run.sh --backend-only` sau khi tạo và cấu hình `backend/.env`. Cách chạy khác, migration và kiểm thử được mô tả trong [hướng dẫn bắt đầu](../docs/getting-started.md) và [tài liệu phát triển](../docs/development.md).

Tài liệu chi tiết nằm trong [`../docs/`](../docs/README.md): [API và xác thực](../docs/api.md), [kiến trúc](../docs/architecture.md), [dữ liệu và migration](../docs/data.md), [AI](../docs/ai.md).
