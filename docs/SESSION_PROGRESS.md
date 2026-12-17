# Tiến trình làm việc với AI — OnisAgent

> **Điểm bắt đầu cho session mới.** Đọc trang này, chạy `git status --short`, rồi chỉ mở tài liệu/mã liên quan đến việc tiếp theo. Cập nhật trang này sau mỗi đợt thay đổi đáng kể; số liệu bên dưới là ảnh chụp tại **17/12/2026**, không tự động phản ánh các commit sau đó.

## Trạng thái workspace

- Repository: `OnisAgent`, nhánh `develop`. Commit nền của các thay đổi hiện tại: `2693a63` (`Migrate domain storage and consolidate project documentation`).
- Các thay đổi intent, checkpoint, dữ liệu, test và báo cáo mô tả bên dưới **đang nằm trong working tree, chưa commit/push** tại thời điểm ghi. `docs/ai-evaluation.md` cũng là tài liệu chưa được Git theo dõi từ đợt đánh giá trước. Giữ các thay đổi này khi làm việc tiếp; kiểm tra trạng thái Git thực tế trước mọi thao tác.
- Người dùng đã yêu cầu gom tài liệu vào `docs/`, đánh giá AI, mở rộng từ 33 → 59 → **100 intent**, huấn luyện tiếp và báo cáo. Đã có lần push trước đó theo yêu cầu riêng; yêu cầu mới nhất **không yêu cầu push**.
- Quy ước do người dùng đưa: trước khi báo hoàn tất, xem diff và chạy test/build liên quan; giữ thay đổi ngoài phạm vi; không push hoặc ghi đè công việc người dùng khi chưa được yêu cầu.

## Những việc đã làm

1. **Tài liệu dự án:** Tập trung hướng dẫn trong `docs/`. [README tài liệu](README.md) là mục lục. [Đánh giá AI ban đầu](ai-evaluation.md) ghi hành vi checkpoint 33 intent tại commit nền; đây là kết quả lịch sử, không phải số đo của checkpoint 100 intent hiện tại.
2. **Mốc 59 intent:** Thêm 26 nhãn tài chính/công việc/hội thoại, bộ dữ liệu `backend/data/expanded/`, script tạo dữ liệu, câu tổng hợp train và checkpoint lưu lại tại `backend/models/checkpoints/kev/kev_intent_model_v59.joblib`. [Báo cáo mốc 59](kev-training-expansion.md): 82,12% accuracy test tổng thể, chỉ 42,31% ở 26 nhãn mới.
3. **Mốc 100 intent:** Giữ 59 nhãn cũ, thêm 41 nhãn (18 tài chính, 18 công việc, 5 hệ thống) theo danh sách tham khảo của người dùng. Dữ liệu `backend/data/intent_100/` có 3.844 câu train gốc mở rộng, 550 validation, 550 test; thêm 421 câu tổng hợp cũ và 829 câu tổng hợp mới chỉ cho train. Checkpoint đang dùng là `backend/models/checkpoints/kev/kev_intent_model.joblib`; có lớp phân biệt nhãn bằng quy tắc tại `backend/src/models/kev/intent_rules_100.py`.
4. **Kết quả 100 intent:** Mô hình riêng đạt **72,91%** trên test. Mô hình cộng quy tắc đạt **83,09% (457/550)**; riêng 67 intent mở rộng đạt **70,52%**, benchmark cũ đạt **78,38%**. Test đã được xem khi phát triển quy tắc, nên 83,09% chỉ là **số đo phát triển**, chưa phải kiểm chứng độc lập. Chi tiết và lệnh tái lập ở [báo cáo 100 intent](kev-training-100.md); số liệu JSON ở `backend/models/reports/`.
5. **Xử lý runtime:** `backend/src/engine/expanded_intents.py` xử lý các truy vấn từ đợt 59 intent bằng dữ liệu nội bộ hoặc nêu giới hạn dữ liệu bên ngoài. `backend/src/engine/intent_100.py` đọc được bốn nhóm truy vấn mới (giao dịch gần nhất, task theo mã, sự kiện nội bộ, lời nhắc); **phần lớn nhãn mới chỉ nhận diện được**, trả `FAILED`/“chưa thực hiện” thay vì tự ghi hoặc xóa dữ liệu. Các handler cũ vẫn ở `backend/src/main.py`.
6. **Hai lỗi đã sửa:** API duyệt chuyển tiền cắt khoảng trắng ở tên tài khoản nguồn/đích; `task.reschedule` cập nhật trực tiếp `deadline` khi đã xác định được hạn mới. Có test hồi quy.

## Vấn đề còn mở

- **Chất lượng intent:** Cần bộ câu tiếng Việt thật, gắn nhãn độc lập và một test mới chưa từng xem. Nhiều nhãn gần nghĩa vẫn dễ lẫn; dữ liệu tổng hợp có thể mơ hồ hoặc sai nhãn. Không dùng 83,09% làm cam kết độ chính xác từng intent.
- **Độ hoàn thiện chức năng:** Không suy ra 100 thao tác từ 100 nhãn. Trong danh sách tham khảo, các trường hợp như nhắc nhở chung, hóa đơn lặp, đánh dấu hóa đơn đã thanh toán và liệt kê sự kiện mới được gộp gần đúng hoặc chưa có handler đầy đủ. Ưu tiên triển khai từng thao tác với kiểm tra slot, quyền và xác nhận phù hợp trước khi đổi phản hồi “chưa thực hiện”.
- **Các lỗi người dùng đã chỉ ra:** `system.undo` chưa hoàn tác thực; luồng khoản vay sau khi duyệt trong app chưa hiển thị kết quả tính trả góp (UC-TN-06 mô tả thiết kế mong muốn); Flutter chưa có màn hình sửa giao dịch, sửa danh mục AI, đăng xuất mọi thiết bị dù API đã có. Chưa xử lý các việc này trong đợt mở rộng intent.
- **Benchmark cũ giảm:** 82,16% ở mốc 59 xuống 78,38% ở mốc 100. Cần đo lại trên câu thực tế và bảo vệ các luồng ghi dữ liệu cũ khỏi nhận nhầm.

## Kiểm tra và điểm mở mã

- Lần kiểm tra backend cuối: **107/107 test đạt**, `git diff --check` không báo lỗi. Chưa chạy lại Flutter test/analyze trong đợt 100 intent vì không sửa mã Flutter.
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
