# Tiến trình làm việc với AI — OnisAgent

> **Điểm bắt đầu cho session mới.** Đọc trang này, chạy `git status --short`, rồi chỉ mở tài liệu/mã liên quan đến việc tiếp theo. Cập nhật trang này sau mỗi đợt thay đổi đáng kể; số liệu bên dưới là ảnh chụp tại **17/12/2026**, không tự động phản ánh các commit sau đó.

## Trạng thái workspace

- Repository: `OnisAgent`, nhánh `develop`. Mốc intent 100, checkpoint, dữ liệu, test và báo cáo đã được commit/push trong `a7d72c7` (`Expand Kev intent coverage to 100 intents`).
- Catalog hiện trạng đủ 100 intent đã được thêm tại `docs/backend/intent-catalog-current.md`; đối chiếu khớp 100/100 lớp của checkpoint. Các thay đổi tài liệu catalog hiện tại còn trong working tree; luôn kiểm tra Git status trước thao tác.
- Người dùng đã yêu cầu gom tài liệu vào `docs/`, đánh giá AI, mở rộng từ 33 → 59 → **100 intent**, huấn luyện, báo cáo, sau đó commit/push. Commit/push đó đã hoàn tất; không push thêm nếu chưa được yêu cầu.
- Quy ước do người dùng đưa: trước khi báo hoàn tất, xem diff và chạy test/build liên quan; giữ thay đổi ngoài phạm vi; không push hoặc ghi đè công việc người dùng khi chưa được yêu cầu.

## Những việc đã làm

1. **Tài liệu dự án:** Tập trung hướng dẫn trong `docs/`. [README tài liệu](README.md) là mục lục. [Đánh giá AI ban đầu](ai-evaluation.md) ghi hành vi checkpoint 33 intent tại commit nền; đây là kết quả lịch sử, không phải số đo của checkpoint 100 intent hiện tại.
2. **Mốc 59 intent:** Thêm 26 nhãn tài chính/công việc/hội thoại, bộ dữ liệu `backend/data/expanded/`, script tạo dữ liệu, câu tổng hợp train và checkpoint lưu lại tại `backend/models/checkpoints/kev/kev_intent_model_v59.joblib`. [Báo cáo mốc 59](kev-training-expansion.md): 82,12% accuracy test tổng thể, chỉ 42,31% ở 26 nhãn mới.
3. **Mốc 100 intent:** Giữ 59 nhãn cũ, thêm 41 nhãn (18 tài chính, 18 công việc, 5 hệ thống) theo danh sách tham khảo của người dùng. Dữ liệu `backend/data/intent_100/` có 3.844 câu train gốc mở rộng, 550 validation, 550 test; thêm 421 câu tổng hợp cũ và 829 câu tổng hợp mới chỉ cho train. Checkpoint đang dùng là `backend/models/checkpoints/kev/kev_intent_model.joblib`; có lớp phân biệt nhãn bằng quy tắc tại `backend/src/models/kev/intent_rules_100.py`.
4. **Kết quả 100 intent:** Mô hình riêng đạt **72,91%** trên test. Mô hình cộng quy tắc đạt **83,09% (457/550)**; riêng 67 intent mở rộng đạt **70,52%**, benchmark cũ đạt **78,38%**. Test đã được xem khi phát triển quy tắc, nên 83,09% chỉ là **số đo phát triển**, chưa phải kiểm chứng độc lập. Chi tiết và lệnh tái lập ở [báo cáo 100 intent](kev-training-100.md); số liệu JSON ở `backend/models/reports/`.
5. **Xử lý runtime:** Các intent được định tuyến tới handler nghiệp vụ trong `backend/src/main.py`, `backend/src/engine/intent_100.py` và `backend/src/engine/expanded_intents.py`. Các thao tác tài chính/công việc/hệ thống nội bộ có đọc/ghi dữ liệu bền vững, làm rõ slot bắt buộc và dùng HITL cho thao tác nhạy cảm; tích hợp ngoài chưa được kết nối thì trả lời rõ giới hạn.
6. **Lỗi đã sửa:** `task.reschedule` phân tích thứ trong tuần và lưu `deadline` mới; event lưu đúng title/start time; nhắc hóa đơn tách tên, số tiền và ngày đến hạn; cập nhật giao dịch gần nhất và giao việc có phản hồi/ghi dữ liệu đúng. Thêm test hồi quy cho các luồng này.
7. **Danh mục intent hiện tại:** `docs/backend/intent-catalog-current.md` liệt kê 100 lớp và trạng thái handler. `app/lib/screens/intent_examples_sheet.dart` cung cấp tra cứu intent; Finance/Task hubs và màn hình record hỗ trợ quản lý ngân sách, nợ, mục tiêu, kế hoạch, giao dịch, task, lịch, lời nhắc, phiên làm việc và bộ nhớ.
8. **QA runtime:** `backend/scripts/intent_qa.py` chạy ba câu đúng nhãn cho mỗi intent qua `/api/v1/chat` trong SQLite cô lập và ghi phản hồi thực tế vào `docs/backend/intent-qa-results.md`. Kết quả gần nhất: 300/300 nhãn đúng; 239 `READY`, 37 `NEED_CLARIFICATION`, 24 `BLOCKED`; cả 24 xác nhận HITL HTTP 200, không có `FAILED`.

## Vấn đề còn mở

- **Chất lượng intent:** Cần bộ câu tiếng Việt thật, gắn nhãn độc lập và một test mới chưa từng xem. Nhiều nhãn gần nghĩa vẫn dễ lẫn; dữ liệu tổng hợp có thể mơ hồ hoặc sai nhãn. Không dùng 83,09% làm cam kết độ chính xác từng intent.
- **Làm rõ trong hội thoại:** 37/300 câu QA yêu cầu thêm dữ liệu còn thiếu (ví dụ số tiền, kỳ hạn, tên bản ghi hoặc thời gian); đây là trạng thái chủ ý thay vì tự đoán. Kiểm tra từng trường hợp trong báo cáo trước khi coi là lỗi parser.
- **Tích hợp ngoài:** Email/lịch ngoài, dữ liệu thị trường/tỷ giá, tư vấn thuế và đầu tư trực tuyến vẫn được hoãn; các handler không giả vờ thực hiện các tác vụ đó.
- **Giới hạn còn lại:** `system.undo` chỉ đề xuất hoàn tác giao dịch gần nhất và cần xác nhận; không phải undo tổng quát. Theo dõi cách hiển thị kết quả kế hoạch vay sau duyệt và tiếp tục cải thiện parser nếu phát sinh ví dụ thực tế mới.
- **Benchmark cũ giảm:** 82,16% ở mốc 59 xuống 78,38% ở mốc 100. Cần đo lại trên câu thực tế và bảo vệ các luồng ghi dữ liệu cũ khỏi nhận nhầm.

## Kiểm tra và điểm mở mã

- Lần kiểm tra hiện tại: **122/122 backend test đạt**, **31 Flutter test đạt**, `flutter analyze` sạch; QA 300/300 nhãn đúng. Các lệnh kiểm thử Docker và Flutter bên dưới vẫn dùng được.
- Các file cần mở trước khi sửa intent: `backend/scripts/data_prep/build_intent_expansion.py`, `backend/scripts/data_prep/build_intent_100.py`, `backend/scripts/training/train_kev_expanded.py`, `backend/scripts/training/evaluate_100_rules.py`, `backend/src/models/kev/intent_rules_100.py`, `backend/src/engine/intent_100.py`, `backend/src/main.py`. Test liên quan: `backend/tests/test_intent_100.py`, `backend/tests/test_expanded_intents.py`, `backend/tests/test_api.py`.
- Ở môi trường hiện tại, dependency Python backend đầy đủ trong image Docker `backend-backend:latest`; chạy từ gốc repository:

```bash
docker run --rm --user 1000:1000 --network none \
  --mount type=bind,src="$PWD/backend",dst=/app -w /app \
  -e DATABASE_URL=postgresql+psycopg://postgres:test@localhost:5432/test \
  -e PYTHONPATH=. -e PYTHONDONTWRITEBYTECODE=1 \
  backend-backend:latest python -m pytest tests -q -p no:cacheprovider
```

Docker có thể cần quyền truy cập socket trong sandbox. Nếu môi trường khác không có image này, dùng hướng dẫn trong [Phát triển và kiểm thử](development.md). Trước khi báo hoàn tất một việc mới, đối chiếu lại Git status, diff, test và cập nhật số liệu trong trang này nếu trạng thái thay đổi.
