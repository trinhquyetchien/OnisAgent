# Cài đặt và chạy cục bộ

## Điều kiện

- Docker Engine với Compose plugin, Flutter SDK, Chrome và `curl` cho `./run.sh`.
- `qrencode` để in QR khi chạy Flutter Web trên điện thoại (`sudo apt install qrencode` trên Ubuntu/Debian).
- Cổng loopback `8000` (API), `55432` (PostgreSQL) và `8025` (Mailpit) còn trống. Flutter Web dùng cổng `7357` mặc định, đổi bằng `WEB_PORT`.
- Nếu chạy Python trực tiếp: Python phù hợp với `backend/requirements.txt`, PostgreSQL và Redis đang chạy, và Ollama cho nhánh suy luận.

## Chạy cả stack

```bash
cp backend/.env.example backend/.env
```

Sửa `backend/.env`: thay `POSTGRES_PASSWORD` và `AUTH_SECRET` bằng giá trị riêng. Nếu dùng Google Sign-In, đặt cùng Web Client ID ở `backend/.env` (`GOOGLE_WEB_CLIENT_ID`) và `app/.env` (`GOOGLE_APP_CLIENT_ID`, tạo từ `app/.env.example`). Không commit file `.env` hoặc đưa SMTP secret vào Flutter.

```bash
./run.sh --check
./run.sh
```

Để mở app trên điện thoại cùng mạng Wi-Fi, chạy `./run.sh --phone` rồi quét QR hiện trên terminal. Script tự lấy IPv4 của máy; nếu lấy sai, chỉ định `LAN_IP`, ví dụ `LAN_IP=192.168.1.10 ./run.sh --phone`. Chế độ này mở API ở cổng 8000 và Flutter Web ở cổng 7357 trên mạng nội bộ. Cho phép hai cổng này qua firewall nếu điện thoại không kết nối được. Đây là Flutter Web trong trình duyệt điện thoại; quyền micro trên HTTP LAN có thể bị trình duyệt giới hạn.

Để cài bản **app Android native** bằng QR, chạy `LAN_IP=192.168.1.10 ./run.sh --android-apk` (thay IP bằng IPv4 Wi-Fi của laptop). Script build APK debug và phát file trên cổng 7358; quét QR, tải `app-debug.apk`, rồi cho phép trình duyệt cài ứng dụng từ nguồn này nếu Android yêu cầu. Giữ terminal mở trong lúc tải. App dùng API `http://<LAN_IP>:8000`. Đây là bản debug phục vụ thử nghiệm, không phải gói phát hành lên Play Store. Nếu điện thoại đã bật USB/Wi-Fi debugging và xuất hiện trong `flutter devices`, có thể chạy trực tiếp từ `app/` bằng `flutter run -d <device-id> --dart-define=API_BASE_URL=http://<LAN_IP>:8000`.

Khi chạy app Android qua USB, mở backend cho điện thoại bằng `BACKEND_BIND_HOST=0.0.0.0 ./run.sh --backend-only`, rồi dùng IPv4 LAN của laptop trong `API_BASE_URL`. Có thể xem IPv4 hiện tại bằng `ip -4 -o addr show scope global`.

`run.sh` xác minh cấu hình, khởi động `db`, `redis`, `ollama`, `mailpit`, build backend, chạy `alembic upgrade head`, kiểm tra `/health`, tải Ollama model nếu thiếu rồi chạy Flutter Web. Lần tải model đầu tiên có thể lâu. Dùng `./run.sh --backend-only` khi chỉ cần API.

| Dịch vụ | URL cục bộ |
|---|---|
| API | `http://127.0.0.1:8000` |
| Swagger | `http://127.0.0.1:8000/docs` |
| Mailpit | `http://127.0.0.1:8025` |
| Flutter Web | `http://localhost:7357` (mặc định) |

Dừng bằng `cd backend && docker compose down`; thao tác này giữ volume dữ liệu. Xem trạng thái bằng `docker compose ps` và log bằng `docker compose logs backend`. Không dùng `down -v` khi cần giữ dữ liệu.

## Chạy backend hoặc Flutter riêng

Từ `backend/`, tạo `.env` và bảo đảm `DATABASE_URL` trỏ đúng PostgreSQL. Compose gán host `db` trong container; tiến trình Python trên máy phải dùng `127.0.0.1:55432` nếu dùng database do Compose mở. Redis trên máy dùng `127.0.0.1:6379`; Compose không công bố cổng Redis, nên cần Redis cục bộ hoặc cấu hình đường kết nối phù hợp. Áp migration trước khi mở API:

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
PYTHONPATH=. python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Từ `app/`, lấy dependency rồi chạy với địa chỉ API phù hợp:

```bash
cd app
flutter pub get
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

Android emulator dùng `http://10.0.2.2:8000`; điện thoại thật cần địa chỉ LAN và cấu hình backend có thể truy cập từ máy đó. `app/run_web.ps1` đọc `app/.env` và chạy Chrome tại cổng 7357 trên Windows.

## Kiểm tra sau khi chạy

- `GET /health` trả 503 khi PostgreSQL/schema chưa sẵn sàng; response báo `model_loaded` khi checkpoint Kev có sẵn.
- Nếu khởi động lỗi Redis, kiểm tra `REDIS_URL` và tình trạng service `redis`.
- Nếu email không đến, mở Mailpit ở cổng 8025 và kiểm tra cấu hình SMTP.
- Nếu chat trả 503, kiểm tra `KEV_MODEL_PATH` hoặc checkpoint mặc định `backend/models/checkpoints/kev/kev_intent_model_query_delete_111_aug3.joblib` (dự phòng: `kev_intent_model.joblib`).
- Nếu nhánh suy luận không trả lời, kiểm tra `docker compose exec ollama ollama list`; model mặc định là `qwen2.5:3b`.
