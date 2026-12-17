# Ứng dụng Flutter

## Màn hình và dịch vụ

`app/lib/main.dart` mở `AuthGate`. Các màn hình `home_screen.dart`, `finance_screen.dart`, `tasks_screen.dart`, `deadlines_screen.dart` lấy dữ liệu từ `AppDataService`, dịch vụ gọi `ApiService` để đọc/ghi backend. `assistant_screen.dart` gọi API chat, hiển thị intent, route, status, quick replies và đồng bộ lại dashboard khi có thay đổi nghiệp vụ. `ApiAuthService` quản lý đăng nhập và refresh token. Các màn hình auth nằm trong `app/lib/screens/auth/`.

`mock_data_service.dart`, `mock_auth_service.dart` và `ai_agent_engine.dart` có mặt cho mock/test hoặc logic cục bộ; các màn hình dữ liệu chính dùng `AppDataService` kết nối API. Trước khi sửa luồng dữ liệu, tìm nơi gọi thực tế trong `app/lib/screens/`.

## API và đăng nhập

`API_BASE_URL` là Flutter build define. Mặc định web/desktop/iOS simulator dùng `http://127.0.0.1:8000`, Android emulator dùng `http://10.0.2.2:8000`. Điện thoại thật cần URL LAN phù hợp. App gắn Bearer access token lên yêu cầu API; refresh token được lưu trong secure storage khi người dùng bật Remember me. Để dùng Google Sign-In, cấu hình `GOOGLE_APP_CLIENT_ID` khi build và `GOOGLE_WEB_CLIENT_ID` ở backend bằng cùng Web OAuth Client ID; web cần origin hợp lệ trong Google Cloud, Android cần OAuth client phù hợp package/signing key. `app/run_web.ps1` hỗ trợ đọc `app/.env` cho Chrome trên Windows.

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
