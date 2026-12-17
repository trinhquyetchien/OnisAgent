# Phát triển và kiểm thử

| Mã nguồn | Trách nhiệm |
|---|---|
| `backend/src/main.py`, `api_auth.py` | API nghiệp vụ, chat, tài khoản |
| `backend/src/database/`, `models/` | Truy cập và định nghĩa dữ liệu PostgreSQL |
| `backend/src/engine/`, `agents/`, `tools/` | Intent, slot, RAG/Ollama, công cụ Decimal |
| `backend/alembic/` | Migration |
| `app/lib/screens/`, `services/` | Flutter UI và kết nối backend |

Từ `backend/`, sau khi cài `requirements.txt` và chuẩn bị môi trường:

```bash
PYTHONPATH=. python -m pytest tests -q
```

Test gồm API, xác thực, storage, intent, session, parser và công cụ tính toán. Một số test dùng SQLite cô lập hoặc mock; kiểm chứng migration trên PostgreSQL cần làm riêng theo [quy trình dữ liệu](data.md). Từ `app/` chạy `flutter analyze` và `flutter test`; dùng `bash -n run.sh` cho script khởi chạy. Lệnh có thể bị giới hạn bởi SDK hoặc dependency của máy; khi báo kết quả cần phân biệt lỗi mã với lỗi môi trường.

Khi đổi endpoint, đồng bộ [API](api.md) và test hợp đồng. Khi đổi schema, cập nhật model, migration và [dữ liệu](data.md). Khi thêm intent, đồng bộ corpus, checkpoint, quy tắc nhận diện, parser/validator, handler, [danh mục](backend/intent-catalog-current.md) và [đánh giá AI](ai.md). Mọi thao tác tiền dùng `Decimal`; mọi route/storage phải lọc theo user. Không đưa secret hoặc `backend/.env` vào repository.

Trước khi báo hoàn tất, kiểm tra `git status`, diff và test/build liên quan; giữ nguyên thay đổi không thuộc việc đang làm. Báo rõ phiên bản checkpoint được đo, tập dữ liệu, số câu và giới hạn của phép đo; không suy diễn chất lượng đầu cuối từ accuracy phân loại.
