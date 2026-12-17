# Phát triển và kiểm thử

## Điểm vào mã nguồn

| Thư mục/file | Trách nhiệm |
|---|---|
| `backend/src/main.py` | Route nghiệp vụ, classify/chat, luồng thực thi |
| `backend/src/api_auth.py` | Route tài khoản, token, OTP |
| `backend/src/database/domain_storage.py` | Truy vấn/ghi dữ liệu nghiệp vụ theo user |
| `backend/src/database/postgres.py` | Engine/session PostgreSQL và kiểm tra schema |
| `backend/src/models/` | SQLAlchemy models |
| `backend/src/engine/` | Session, slot validation, template phản hồi |
| `backend/src/agents/` | Ollama và các thành phần suy luận |
| `backend/src/tools/` | Công cụ tính tiền bằng Decimal |
| `backend/alembic/` | Migration |
| `app/lib/services/` | API, auth, dữ liệu ứng dụng, voice |
| `app/lib/screens/` | UI |

## Kiểm thử

Từ `backend/` với dependency đã cài và môi trường test phù hợp:

```bash
PYTHONPATH=. python -m pytest tests/
```

Bộ test gồm API, auth, domain storage, session/slot, công cụ tính toán, Ollama/agent và chuẩn hóa tiếng Việt. Một số test dùng SQLite tách biệt và fixture mock; chúng không chứng minh migration PostgreSQL trên server thật. Với schema, thử Alembic trên PostgreSQL riêng theo [hướng dẫn migration](backend/development/database-migration-guide.md).

Từ `app/`:

```bash
flutter analyze
flutter test
```

Kiểm tra định dạng shell bằng `bash -n run.sh`. Sau khi chỉnh tài liệu, kiểm tra liên kết tương đối và so lại lệnh/biến môi trường với `run.sh`, Compose, `.env.example`, Pydantic schema và Flutter build define. Khi cập nhật API, cập nhật [API](api.md) và tài liệu chi tiết trong `docs/backend/`; khi đổi bảng, cập nhật [dữ liệu](data.md) và schema/ERD.

## Quy trình thay đổi

Giữ migration độc lập với startup; không dùng `Base.metadata.create_all()` thay Alembic. Kiểm tra quyền truy cập theo user ở route/storage khi thêm endpoint. Dùng `Decimal` cho tính toán tiền ở backend. Khi thêm intent, đồng bộ checkpoint/huấn luyện, parser, validator, handler và tài liệu; một tên trong catalog chưa có handler không có nghĩa là tính năng đã hoàn thành. Không đưa credential hoặc nội dung `backend/.env` vào repository.
