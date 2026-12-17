# Ứng dụng Flutter

## Màn hình và dịch vụ

`app/lib/main.dart` mở `AuthGate`. Các màn hình `home_screen.dart`, `finance_screen.dart`, `tasks_screen.dart`, `deadlines_screen.dart` lấy dữ liệu từ `AppDataService`, dịch vụ gọi `ApiService` để đọc/ghi backend. `assistant_screen.dart` gọi API chat, hiển thị intent, route, status, quick replies và đồng bộ lại dashboard khi có thay đổi nghiệp vụ. `ApiAuthService` quản lý đăng nhập và refresh token. Các màn hình auth nằm trong `app/lib/screens/auth/`.

`mock_data_service.dart`, `mock_auth_service.dart` và `ai_agent_engine.dart` có mặt cho mock/test hoặc logic cục bộ; các màn hình dữ liệu chính dùng `AppDataService` kết nối API. Trước khi sửa luồng dữ liệu, tìm nơi gọi thực tế trong `app/lib/screens/`.

App mobile và web dùng cùng mã Flutter. Tab **Trợ lý AI** nhận văn bản/giọng nói và tự xử lý intent; các tab còn lại cho người dùng thao tác trực tiếp với dữ liệu nội bộ:

| Nhóm intent có dữ liệu nội bộ | Giao diện thủ công |
|---|---|
| Giao dịch, phân loại thu/chi | Tài chính → Giao dịch |
| Ngân sách, cảnh báo ngân sách | Tài chính → Ngân sách / Cảnh báo ngân sách |
| Mục tiêu, góp/rút quỹ | Tài chính → Tiết kiệm / Góp quỹ |
| Khoản nợ, trả nợ | Tài chính → Nợ / Lịch sử trả nợ |
| Công việc, lịch, nhắc nhở, kế hoạch, phiên làm việc | Công việc → các tab tương ứng |
| Thông tin đã ghi nhớ | Công việc → Đã ghi nhớ |

Góp/rút quỹ và trả nợ dùng API chuyên biệt để cập nhật số dư và lịch sử cùng lúc. Các intent chỉ đọc được thể hiện qua danh sách, biểu đồ hoặc câu trả lời của trợ lý. Các intent phụ thuộc dịch vụ ngoài (email, lịch ngoài, tỷ giá, giá thị trường) chưa có nguồn dữ liệu/tích hợp nên không được trình bày như thao tác đã thực hiện; xem [danh mục intent](backend/intent-catalog-current.md).

## API và đăng nhập

`API_BASE_URL` là Flutter build define. Mặc định web/desktop/iOS simulator dùng `http://127.0.0.1:8000`, Android emulator dùng `http://10.0.2.2:8000`. Điện thoại thật cần URL LAN phù hợp. App gắn Bearer access token lên yêu cầu API, tự làm mới khi hết hạn hoặc nhận 401 rồi thử lại một lần; refresh token được lưu trong secure storage khi người dùng bật Remember me. Để dùng Google Sign-In, cấu hình `GOOGLE_APP_CLIENT_ID` khi build và `GOOGLE_WEB_CLIENT_ID` ở backend bằng cùng Web OAuth Client ID; web cần origin hợp lệ trong Google Cloud, Android cần OAuth client phù hợp package/signing key. `app/run_web.ps1` hỗ trợ đọc `app/.env` cho Chrome trên Windows.

## Giọng nói

`VoiceService` dùng `speech_to_text` với locale `vi_VN` và `flutter_tts` để đọc phản hồi. Mic có chế độ nhấn để bật/tắt và nhấn giữ để nói. Chỉ transcript được gửi đến `/api/v1/chat` với `response_mode: voice`; âm thanh không được tải lên API. Nhận dạng có thể do trình duyệt hoặc hệ điều hành xử lý. Web cần localhost/HTTPS và trình duyệt hỗ trợ Web Speech API; Linux hiện dùng text chat, hỗ trợ nhận dạng trên Windows phụ thuộc plugin/nền tảng. Nếu quyền micro bị từ chối, ô chat văn bản vẫn dùng được.

## Chạy và kiểm tra

```bash
cd app
flutter pub get
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000
flutter analyze
flutter test
```

Xem [cài đặt cả stack](getting-started.md) và [API](api.md). Các lệnh test cần Flutter SDK phù hợp `app/pubspec.yaml`.
