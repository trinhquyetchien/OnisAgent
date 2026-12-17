# OnisAgent

OnisAgent là ứng dụng quản lý thu chi, công việc và hội thoại trợ lý bằng tiếng Việt. Repository gồm API FastAPI trong `backend/`, ứng dụng Flutter trong `app/` và toàn bộ tài liệu kỹ thuật trong [`docs/`](docs/README.md).

Dự án do nhóm sinh viên VKU, Đại học Đà Nẵng, phát triển cho Da Nang AI4Life.

## Chạy nhanh

Cần Docker + Docker Compose, Flutter SDK, Chrome và `curl`. Tạo `backend/.env` từ `backend/.env.example`, thay `POSTGRES_PASSWORD` và `AUTH_SECRET` bằng giá trị riêng, sau đó chạy:

```bash
./run.sh
```

Script khởi động PostgreSQL, Redis, Ollama, Mailpit, áp dụng Alembic migration và mở Flutter Web. API ở `http://127.0.0.1:8000`, Swagger ở `/docs`, hộp thư thử nghiệm ở `http://127.0.0.1:8025`. Dùng `./run.sh --check` để kiểm tra cấu hình hoặc `./run.sh --backend-only` để chỉ chạy backend.

Xem [hướng dẫn cài đặt chi tiết](docs/getting-started.md) trước khi chạy trực tiếp trên máy, thiết lập Google Sign-In hoặc dùng thiết bị di động.

## Tài liệu

- [Mục lục và trạng thái tài liệu](docs/README.md)
- [Kiến trúc và luồng dữ liệu](docs/architecture.md)
- [API và xác thực](docs/api.md)
- [PostgreSQL, Redis và migration](docs/data.md)
- [Ứng dụng Flutter](docs/flutter.md)
- [Phát triển và kiểm thử](docs/development.md)
- [Kev, RAG và đánh giá AI](docs/ai.md)
- [Danh mục 111 intent](docs/backend/intent-catalog-current.md)

Mã nguồn, migration và OpenAPI của bản chạy là căn cứ khi hành vi thay đổi.
