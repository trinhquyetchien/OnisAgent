# Tài liệu OnisAgent

Bộ tài liệu này mô tả ứng dụng hiện tại. Mã nguồn, migration và OpenAPI của bản chạy là nguồn xác nhận cuối cùng khi hành vi thay đổi.

| Trang | Nội dung |
|---|---|
| [Bắt đầu](getting-started.md) | Cấu hình, chạy Docker/Flutter và xử lý lỗi thường gặp |
| [Kiến trúc](architecture.md) | Thành phần, luồng chat, xác nhận thao tác và giới hạn |
| [API](api.md) | Endpoint, xác thực, payload và trạng thái |
| [Dữ liệu](data.md) | PostgreSQL, Redis, schema và migration |
| [Flutter](flutter.md) | Màn hình, đăng nhập, giọng nói và kiểm thử |
| [AI](ai.md) | Kev/RAG/Ollama, dữ liệu huấn luyện và kết quả đánh giá |
| [Danh mục 111 intent](backend/intent-catalog-current.md) | Nhãn, mục đích và trạng thái xử lý; được RAG đọc trực tiếp |
| [Phát triển](development.md) | Điểm vào mã nguồn, kiểm thử và quy trình cập nhật |

Các mô hình, dữ liệu và báo cáo chi tiết nằm trong `backend/models/` và `backend/data/`. Những bản thiết kế lịch sử đã được thay bằng mô tả hiện trạng ở các trang trên.
