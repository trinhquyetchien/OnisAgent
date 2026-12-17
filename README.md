# OnisAgent

OnisAgent là ứng dụng quản lý thu chi, công việc và hội thoại trợ lý bằng tiếng Việt. Repository gồm API FastAPI trong `backend/`, ứng dụng Flutter trong `app/` và toàn bộ tài liệu kỹ thuật trong [`docs/`](docs/README.md).

## Chạy nhanh

Cần Docker + Docker Compose, Flutter SDK, Chrome và `curl`. Tạo `backend/.env` từ `backend/.env.example`, thay `POSTGRES_PASSWORD` và `AUTH_SECRET` bằng giá trị riêng, sau đó chạy:

```bash
./run.sh
```

Script khởi động PostgreSQL, Redis, Ollama, Mailpit, áp dụng Alembic migration và mở Flutter Web. API ở `http://127.0.0.1:8000`, Swagger ở `/docs`, hộp thư thử nghiệm ở `http://127.0.0.1:8025`. Dùng `./run.sh --check` để kiểm tra cấu hình hoặc `./run.sh --backend-only` để chỉ chạy backend.

Xem [hướng dẫn cài đặt chi tiết](docs/getting-started.md) trước khi chạy trực tiếp trên máy, thiết lập Google Sign-In hoặc dùng thiết bị di động.

## Tài liệu

- [Mục lục và trạng thái tài liệu](docs/README.md)
- [Tổng quan sản phẩm và phạm vi đã triển khai](docs/overview.md)
- [Kiến trúc và luồng dữ liệu](docs/architecture.md)
- [API và xác thực](docs/api.md)
- [PostgreSQL, Redis và migration](docs/data.md)
- [Ứng dụng Flutter](docs/flutter.md)
- [Phát triển và kiểm thử](docs/development.md)

Các [ADR](docs/adr/README.md) ghi lại quyết định thiết kế theo thời điểm; mã nguồn và tài liệu vận hành trong `docs/` là căn cứ cho tính năng hiện có.
