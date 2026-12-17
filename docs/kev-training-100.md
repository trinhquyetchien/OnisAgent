# Báo cáo mở rộng Kev lên 100 intent

## Phạm vi và cách đối chiếu danh sách tham khảo

Mô hình giữ nguyên 59 nhãn của phiên bản trước và bổ sung **41 nhãn**: 18 tài chính, 18 công việc, 5 hệ thống. Danh sách 100 tình huống người dùng đưa ra được dùng làm taxonomy tham khảo; một số tình huống chung nhãn vì cùng thao tác và đối tượng, ví dụ `record_expense` → `finance.add_expense`, `get_total_expense` → `finance.query_expense`, `calculate_required_savings` → `finance.savings_projection`, `get_overdue_tasks` → `task.query_overdue`, `get_capabilities` → `system.help`, `undo_action` → `system.undo`. Các nhãn cũ vẫn giữ tên để không phá tương thích API và dữ liệu đã train.

| Nhóm | 41 nhãn mới |
|---|---|
| Giao dịch và phân tích | `finance.update_transaction`, `finance.delete_transaction`, `finance.get_transaction`, `finance.categorize_transaction`, `finance.record_refund`, `finance.spending_trend`, `finance.unusual_spending` |
| Ngân sách và tiết kiệm | `finance.delete_budget`, `finance.remaining_budget`, `finance.check_budget_limit`, `finance.allocate_budget`, `finance.forecast_budget`, `finance.set_budget_alert`, `finance.update_saving_goal`, `finance.delete_saving_goal`, `finance.add_saving_contribution`, `finance.withdraw_savings`, `finance.calculate_saving_interest` |
| Task | `task.update`, `task.reopen`, `task.get`, `task.set_priority`, `task.set_deadline`, `task.create_subtask`, `task.assign`, `task.break_down`, `task.record_work_session` |
| Lịch và nhắc nhở | `task.update_event`, `task.delete_event`, `task.get_event`, `task.detect_schedule_conflict`, `task.update_reminder`, `task.delete_reminder`, `task.snooze_reminder`, `task.complete_reminder`, `task.list_reminders` |
| Agent | `system.remember_information`, `system.forget_information`, `system.recall_information`, `system.confirm_action`, `system.reject_action` |

Một số tình huống tham khảo vẫn chỉ được gộp gần đúng: `create_reminder` hiện gần nhất với `cross.bill_due_reminder` (chỉ hóa đơn); `create_recurring_bill` chưa có thao tác lặp thực; `mark_bill_paid` gần với `finance.pay_bill` nhưng chưa cập nhật bản ghi hóa đơn; `list_events` gần với truy vấn task/sự kiện nội bộ. `out_of_scope` đi vào `system.general_chat` nếu được nhận diện. Cần tách thêm các nhãn này ở phiên bản sau nếu muốn đáp ứng chính xác toàn bộ 100 định nghĩa tham khảo.

## Trạng thái thực thi

Phân loại 100 nhãn **không đồng nghĩa 100 thao tác đã hoàn thiện**. Lớp xử lý `backend/src/engine/intent_100.py` đọc được giao dịch gần nhất, task theo mã, sự kiện nội bộ và lời nhắc đã lưu. Các nhãn mới còn lại trả lời rõ **“chưa thực hiện”** và trạng thái `FAILED`; chúng không ghi hay xóa dữ liệu. Điều này đặc biệt cần cho nhóm chỉnh sửa, xóa và xác nhận. Các intent cũ vẫn chạy theo handler hiện có. Hai lỗi liên quan đã sửa: API duyệt chuyển tiền cắt khoảng trắng hai tên tài khoản, và dời lịch cập nhật `deadline` thay vì chỉ lưu `new_deadline`.

Lỗi `system.undo` chỉ phản hồi mà chưa hoàn tác, luồng khoản vay chưa hiển thị kết quả sau duyệt và các màn hình Flutter còn thiếu vẫn chưa được giải quyết trong lần mở rộng classifier này.

## Dữ liệu và phương pháp

`backend/scripts/data_prep/build_intent_100.py` dùng nguyên ba split 59 nhãn, thêm tám câu gốc viết tay cho mỗi nhãn mới. Sáu câu gốc cho train, câu thứ bảy cho validation và câu thứ tám cho test. Bốn biến thể tiền tố của cùng câu gốc luôn ở cùng split. Tập cơ sở gồm **3.844 train, 550 validation, 550 test**; test có 41×4 câu thuộc 41 nhãn mới. Bộ train còn có **421 câu tổng hợp của phiên bản 59 nhãn** và **829 câu Qwen2.5:3b** chỉ dành cho 41 nhãn mới. Bộ 829 câu đã loại 124 câu chứa từ ngoại ngữ không phù hợp; vẫn có nguy cơ câu mơ hồ hoặc gắn sai nhãn. Câu tổng hợp không được đưa vào validation/test; script train kiểm tra trùng lặp chính xác giữa các split.

Mô hình tiếp tục dùng TF-IDF từ/ký tự và LinearSVC hiệu chỉnh xác suất. Chạy từ thư mục `backend/`:

```bash
PYTHONPATH=. python scripts/data_prep/build_intent_100.py
KEV_DATASET=intent_100 KEV_RUN=review KEV_USE_SYNTHETIC=1 KEV_NEW_REPEAT=3 PYTHONPATH=. python scripts/training/train_kev_expanded.py
KEV_MODEL=kev_intent_model_review.joblib PYTHONPATH=. python scripts/training/evaluate_100_rules.py
python -m pytest tests -q
```

## Kết quả và giới hạn

| Lần đo | Validation accuracy | Test accuracy | Test macro F1 | 33 intent cũ trên test | 67 intent mở rộng trên test | Benchmark cũ bên ngoài |
|---|---:|---:|---:|---:|---:|---:|
| 100 nhãn, trước tăng dữ liệu cho 41 nhãn mới | 71,64% | 71,27% | 55,42% | 96,45% | 44,78% | 80,00% |
| Checkpoint sau lọc dữ liệu, **mô hình riêng** | 74,55% | 72,91% | 59,52% | 96,10% | 48,51% | 77,84% |
| **Mô hình + quy tắc phân biệt**, đang chạy | 78,55% | **83,09%** (457/550) | 73,67% | 95,04% (268/282) | 70,52% (189/268) | 78,38% (145/185) |

Checkpoint chạy thật nằm ở `backend/models/checkpoints/kev/kev_intent_model.joblib`; checkpoint 59 intent được giữ ở `kev_intent_model_v59.joblib`. `backend/src/models/kev/intent_rules_100.py` áp dụng các dấu hiệu ngôn ngữ để tách những cặp nhãn gần nhau, ví dụ hỏi ngân sách so với sửa ngân sách, tra cứu so với xóa giao dịch. Kết quả trên 80% là **toàn hệ thống mô hình + quy tắc**, không phải accuracy của mô hình học máy riêng. JSON số đo ở `backend/models/reports/kev_expanded_metrics_v100_clean.json` và `backend/models/reports/kev_100_rules_kev_intent_model.json`.

Kết quả vẫn có giới hạn đáng kể: độ chính xác intent mở rộng chỉ 70,52%; benchmark cũ giảm từ 82,16% ở mốc 59 intent xuống 78,38%. Tập test có bốn biến thể cho mỗi câu gốc nên số câu độc lập ít hơn số hàng. Các nhãn gần nhau như xem/sửa/xóa cùng đối tượng vẫn dễ nhầm; accuracy phân loại cũng không đo độ đúng slot hoặc chất lượng câu trả lời. Tập test đã được xem khi phát triển quy tắc, vì vậy **83,09% là số đo phát triển, chưa phải xác nhận độc lập**. Cần một bộ câu thật mới, chưa từng xem, trước khi đặt mục tiêu chất lượng sản phẩm.

Bộ kiểm thử backend sau tích hợp: **107 test đạt**. Hai lỗi chuyển tiền và dời lịch được kiểm tra hồi quy. Không có kiểm thử Flutter trong lần này vì không thay mã app.
