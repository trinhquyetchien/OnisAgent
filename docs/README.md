# Tài liệu OnisAgent

Tài liệu này mô tả mã nguồn trong repository tại thời điểm cập nhật. Khi một thiết kế cũ khác hành vi hiện tại, ưu tiên mã nguồn, migration và các trang **Hiện trạng** dưới đây.

## Bắt đầu và vận hành

| Tài liệu | Nội dung |
|---|---|
| [Tổng quan](overview.md) | Mục tiêu, tính năng đã có, giới hạn |
| [Cài đặt và chạy](getting-started.md) | Docker Compose, cấu hình, URL, lỗi thường gặp |
| [Kiến trúc](architecture.md) | Thành phần, luồng chat, xử lý intent và HITL |
| [API](api.md) | Endpoint, request/response và xác thực |
| [Dữ liệu](data.md) | PostgreSQL, Redis, migration, quan hệ và giới hạn |
| [Flutter](flutter.md) | Màn hình, API, Google Sign-In, giọng nói |
| [Phát triển và kiểm thử](development.md) | Cấu trúc mã, test, quy trình cập nhật |

## Tài liệu tham khảo chi tiết

- [Tích hợp AI](backend/ai-integration.md), [voice chat](backend/voice-chat-architecture.md), [danh mục intent](backend/intent_catalog.md).
- [API gốc](backend/api-specification.md), [API xác thực](backend/api/authentication.md), [kiến trúc xác thực](backend/architecture/authentication.md).
- [Schema PostgreSQL](backend/database/schema.md), [ERD](backend/database/erd.md), [ràng buộc và chỉ mục](backend/database/constraints-and-indexes.md), [quan hệ](backend/database/relationships.md), [lịch sử migration](backend/database/migration-history.md), [hướng dẫn migration](backend/development/database-migration-guide.md).
- [ADR](adr/README.md) ghi lại quyết định theo thời điểm. [Luồng end-to-end ban đầu](backend/end_to_end_flow.md) và [intent catalog mở rộng](backend/intent_catalog.md) chứa cả đề xuất chưa triển khai; xem chú thích đầu mỗi trang.

Các README tại gốc, `backend/` và `app/` chỉ dẫn đến tài liệu tại đây. README của bộ ảnh mặc định iOS vẫn nằm cạnh tài nguyên Flutter tương ứng.
