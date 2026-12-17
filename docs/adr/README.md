# Architecture Decision Records

ADR ghi lại ý định và bối cảnh của từng quyết định lúc được viết. Trạng thái `Accepted` trong bản gốc không có nghĩa mọi thành phần đã triển khai. Xem [kiến trúc hiện tại](../architecture.md), [dữ liệu](../data.md) và [API](../api.md) khi cần mô tả bản đang chạy.

| ADR | Chủ đề | Tình trạng so với mã hiện tại |
|---|---|---|
| [0001](ADR-0001-decimal-money-calculation.md) | Tính tiền bằng Decimal | Công cụ Decimal ở backend; phần Lambda là thiết kế |
| [0002](ADR-0002-dual-path-architecture-swarm.md) | Kev Fast Path và reasoning | Kev/Ollama có trong chat; Bedrock/Strands swarm trong ADR không phải luồng chính |
| [0003](ADR-0003-dynamodb-s3-hybrid-storage.md) | DynamoDB/S3 | **Đã thay thế trong ứng dụng hiện tại** bằng PostgreSQL cho dữ liệu nghiệp vụ và Redis cho phiên chat |
| [0004](ADR-0004-human-in-the-loop-workflow.md) | HITL | Có endpoint approve và một số chốt; hành vi chi tiết theo route trong API hiện tại |
| [0005](ADR-0005-voice-first-pipeline.md) | Giọng nói | Flutter dùng STT/TTS qua thiết bị/trình duyệt; không triển khai Whisper/Polly trong luồng hiện tại |
| [0006](ADR-0006-domain-split-intent-slot-clarification.md) | Intent/slot và hỏi làm rõ | Có validator/session; catalog trong ADR chứa cả ý tưởng chưa đủ handler |
