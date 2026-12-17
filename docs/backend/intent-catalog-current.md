# Danh mục intent hiện tại

Trang này liệt kê 111 nhãn của checkpoint Kev
`backend/models/checkpoints/kev/kev_intent_model_query_delete_111_aug3.joblib`.
API ưu tiên checkpoint này khi tệp có mặt; `KEV_MODEL_PATH` có thể chọn tệp khác,
và bản 100 nhãn là phương án dự phòng. Trạng thái xử lý được đối chiếu với
`backend/src/engine/`, `backend/src/main.py` và checkpoint. Nếu thay checkpoint,
hãy đối chiếu lại toàn bộ danh sách lớp.

## Cách đọc trạng thái

- **Kế thừa (59):** Có trong checkpoint 59 nhãn. Đây là nhãn đã tồn tại trước
  đợt mở rộng mới nhất; mức hoàn thiện vẫn tùy handler, không được suy ra chỉ
  từ việc có tên intent.
- **Đọc / giới hạn:** Handler mở rộng trong `expanded_intents.py` trả dữ liệu
  nội bộ ở những trường hợp hỗ trợ, hoặc báo rõ khi cần nguồn dữ liệu/tích hợp
  chưa có.
- **Mới, đã có xử lý đọc:** Đọc dữ liệu đã lưu trong `intent_100.py`.
- **Mới, có handler:** Các intent mới được định tuyến tới handler nghiệp vụ.
  Handler có thể hỏi thêm slot bắt buộc, yêu cầu xác nhận HITL, hoặc nêu rõ
  giới hạn tích hợp; không suy ra thao tác thành công nếu chưa thực hiện.

**Lưu ý:** Có nhãn trong checkpoint không đồng nghĩa câu hỏi luôn đủ slot hoặc
thao tác đã hoàn tất. QA 300 câu của bản 100 nhãn là kết quả lịch sử; xem
[đánh giá AI](../ai.md). Luồng HITL phụ thuộc từng action; API ghi dữ liệu trực
tiếp vẫn tồn tại. Intent được định tuyến theo quy tắc và confidence trong
`backend/src/main.py`.

## Tài chính — 54 intent

| Intent | Mục đích | Trạng thái |
|---|---|---|
| `finance.add_expense` | Ghi nhận khoản chi | Kế thừa (59) |
| `finance.add_income` | Ghi nhận khoản thu | Kế thừa (59) |
| `finance.add_saving_contribution` | Nạp tiền vào mục tiêu tiết kiệm | Mới, có handler |
| `finance.affordability_check` | Kiểm tra khả năng chi trả theo dữ liệu đã ghi | Đọc / giới hạn |
| `finance.allocate_budget` | Phân bổ ngân sách | Mới, có handler |
| `finance.budget_plan` | Lập kế hoạch ngân sách | Kế thừa (59) |
| `finance.calculate_saving_interest` | Tính lãi tiết kiệm | Mới, có handler |
| `finance.categorize_transaction` | Phân loại giao dịch | Mới, có handler |
| `finance.check_budget_limit` | Kiểm tra vượt hạn mức ngân sách | Mới, có handler |
| `finance.compare_periods` | So sánh các kỳ tài chính | Đọc / giới hạn |
| `finance.debt_repay` | Ghi nhận trả/thu hồi nợ | Kế thừa (59) |
| `finance.delete_budget` | Xóa ngân sách | Mới, có handler |
| `finance.delete_budget_alert` | Xóa cảnh báo ngân sách | Mới, có handler |
| `finance.delete_debt` | Xóa khoản nợ và lịch sử trả nợ liên kết | Mới, có handler |
| `finance.delete_debt_repayment` | Xóa một lần trả nợ và hoàn lại dư nợ | Mới, có handler |
| `finance.delete_saving_goal` | Xóa mục tiêu tiết kiệm | Mới, có handler |
| `finance.delete_savings_contribution` | Xóa khoản góp và điều chỉnh số dư quỹ | Mới, có handler |
| `finance.delete_transaction` | Xóa giao dịch | Mới, có handler |
| `finance.exchange_rate` | Hỏi tỷ giá | Đọc / giới hạn |
| `finance.financial_report` | Báo cáo, phân tích tài chính | Kế thừa (59) |
| `finance.forecast_budget` | Dự báo ngân sách | Mới, có handler |
| `finance.get_balance` | Tra cứu số dư | Kế thừa (59) |
| `finance.get_transaction` | Xem giao dịch gần nhất đã lưu | Mới, đã có xử lý đọc |
| `finance.investment_question` | Hỏi về đầu tư | Đọc / giới hạn |
| `finance.loan_installment_plan` | Tính kế hoạch trả góp khoản vay | Kế thừa (59) |
| `finance.market_price` | Hỏi giá thị trường | Đọc / giới hạn |
| `finance.pay_bill` | Ghi nhận thanh toán hóa đơn | Kế thừa (59) |
| `finance.query_budget` | Tra cứu ngân sách đã lưu | Đọc / giới hạn |
| `finance.query_budget_alert` | Tra cứu cảnh báo ngân sách | Mới, đã có xử lý đọc |
| `finance.query_category_total` | Tổng chi theo danh mục | Đọc / giới hạn |
| `finance.query_debt` | Tra cứu khoản nợ | Kế thừa (59) |
| `finance.query_debt_repayments` | Tra cứu lịch sử trả nợ | Mới, đã có xử lý đọc |
| `finance.query_expense` | Tổng hợp khoản chi đã ghi | Đọc / giới hạn |
| `finance.query_income` | Tổng hợp khoản thu đã ghi | Đọc / giới hạn |
| `finance.query_recurring_bills` | Tra cứu hóa đơn định kỳ đã lưu | Đọc / giới hạn |
| `finance.query_savings_progress` | Tra cứu tiến độ mục tiêu tiết kiệm | Đọc / giới hạn |
| `finance.query_savings_contributions` | Tra cứu lịch sử góp quỹ | Mới, đã có xử lý đọc |
| `finance.query_transactions` | Tra cứu lịch sử giao dịch | Kế thừa (59) |
| `finance.record_debt` | Ghi nhận khoản nợ | Kế thừa (59) |
| `finance.record_refund` | Ghi nhận khoản hoàn tiền | Mới, có handler |
| `finance.remaining_budget` | Tra cứu ngân sách còn lại | Mới, có handler |
| `finance.savings_goal` | Tạo mục tiêu tiết kiệm | Kế thừa (59) |
| `finance.savings_projection` | Ước tính lộ trình tiết kiệm | Đọc / giới hạn |
| `finance.set_budget_alert` | Đặt cảnh báo ngân sách | Mới, có handler |
| `finance.spending_trend` | Xem xu hướng chi tiêu | Mới, có handler |
| `finance.split_bill` | Tính chia hóa đơn | Kế thừa (59) |
| `finance.tax_question` | Hỏi về thuế | Đọc / giới hạn |
| `finance.top_expenses` | Liệt kê các khoản chi lớn nhất đã ghi | Đọc / giới hạn |
| `finance.transfer` | Chuyển tiền | Kế thừa (59) |
| `finance.unusual_spending` | Phát hiện chi tiêu bất thường | Mới, có handler |
| `finance.update_budget` | Cập nhật ngân sách | Kế thừa (59) |
| `finance.update_saving_goal` | Cập nhật mục tiêu tiết kiệm | Mới, có handler |
| `finance.update_transaction` | Sửa giao dịch | Mới, có handler |
| `finance.withdraw_savings` | Rút tiền từ mục tiêu tiết kiệm | Mới, có handler |

## Công việc và lịch — 44 intent

`task.set_alarm` là intent bổ sung cho ứng dụng Android: “Cài báo thức lúc 7 giờ 30” hoặc “Hẹn giờ sau 15 phút”. Intent này được đưa vào danh sách Ollama có thể chọn khi Kev dưới ngưỡng; checkpoint Kev 111 nhãn hiện chưa chứa nhãn này. Android chuyển yêu cầu sang ứng dụng Đồng hồ để chuông vẫn hoạt động khi OnisAgent đóng. Hẹn giờ hỗ trợ tối đa 24 giờ; báo thức theo giờ áp dụng cho lần tiếp theo của giờ đó.

| Intent | Mục đích | Trạng thái |
|---|---|---|
| `task.assign` | Giao việc/phân công người phụ trách | Mới, có handler |
| `task.break_down` | Chia nhỏ công việc thành bước | Mới, có handler |
| `task.cancel` | Hủy hoặc tạm hoãn công việc | Kế thừa (59) |
| `task.complete` | Đánh dấu công việc hoàn tất | Kế thừa (59) |
| `task.complete_reminder` | Đánh dấu lời nhắc đã xử lý | Mới, có handler |
| `task.create` | Tạo công việc | Kế thừa (59) |
| `task.create_recurring` | Tạo công việc lặp lại | Kế thừa (59) |
| `task.create_subtask` | Tạo công việc con | Mới, có handler |
| `task.delete` | Xóa công việc (API hiện có thể yêu cầu HITL) | Kế thừa (59) |
| `task.delete_event` | Xóa sự kiện lịch | Mới, có handler |
| `task.delete_reminder` | Xóa lời nhắc | Mới, có handler |
| `task.delete_work_session` | Xóa phiên làm việc | Mới, có handler |
| `task.detect_schedule_conflict` | Phát hiện xung đột lịch | Mới, có handler |
| `task.estimate_workload` | Ước lượng khối lượng công việc | Đọc / giới hạn |
| `task.external_calendar` | Tương tác lịch bên ngoài | Đọc / giới hạn |
| `task.external_email` | Tương tác email bên ngoài | Đọc / giới hạn |
| `task.find_free_time` | Tìm thời gian trống | Đọc / giới hạn |
| `task.get` | Xem công việc theo mã | Mới, đã có xử lý đọc |
| `task.get_event` | Đọc sự kiện nội bộ đã lưu | Mới, đã có xử lý đọc |
| `task.list_reminders` | Liệt kê lời nhắc đã lưu | Mới, đã có xử lý đọc |
| `task.plan_schedule` | Lập kế hoạch lịch làm việc | Kế thừa (59) |
| `task.prioritize` | Sắp xếp thứ tự ưu tiên công việc | Đọc / giới hạn |
| `task.query_by_tag` | Tra cứu việc theo nhãn/dự án | Kế thừa (59) |
| `task.query_completed` | Tra cứu việc đã hoàn thành | Kế thừa (59) |
| `task.query_deadline` | Tra cứu deadline | Kế thừa (59) |
| `task.query_overdue` | Tra cứu việc quá hạn | Đọc / giới hạn |
| `task.query_priority` | Liệt kê việc ưu tiên cao | Đọc / giới hạn |
| `task.query_project` | Tra cứu công việc theo dự án | Đọc / giới hạn |
| `task.query_recurring` | Tra cứu công việc định kỳ | Đọc / giới hạn |
| `task.query_today` | Tra cứu việc hôm nay | Kế thừa (59) |
| `task.query_upcoming` | Tra cứu việc sắp đến hạn | Đọc / giới hạn |
| `task.query_work_session` | Tra cứu phiên làm việc | Mới, đã có xử lý đọc |
| `task.record_work_session` | Ghi nhận phiên làm việc | Mới, có handler |
| `task.reopen` | Mở lại công việc đã hoàn tất | Mới, có handler |
| `task.reschedule` | Dời deadline/lịch công việc | Kế thừa (59) |
| `task.schedule_event` | Tạo sự kiện/cuộc hẹn | Kế thừa (59) |
| `task.search` | Tìm công việc theo từ khóa | Kế thừa (59) |
| `task.set_deadline` | Đặt deadline cho công việc | Mới, có handler |
| `task.set_priority` | Đặt mức ưu tiên | Mới, có handler |
| `task.snooze_reminder` | Hoãn lời nhắc | Mới, có handler |
| `task.summary` | Tóm tắt tình hình công việc | Đọc / giới hạn |
| `task.update` | Cập nhật công việc | Mới, có handler |
| `task.update_event` | Cập nhật sự kiện lịch | Mới, có handler |
| `task.update_reminder` | Cập nhật lời nhắc | Mới, có handler |

## Giao thoa — 4 intent

| Intent | Mục đích | Trạng thái |
|---|---|---|
| `cross.bill_due_reminder` | Nhắc hạn hóa đơn, có thể kèm số tiền | Kế thừa (59) |
| `cross.delete_plan` | Xóa kế hoạch đã lưu | Mới, có handler |
| `cross.plan_expense_task` | Lập kế hoạch công việc gắn chi phí | Kế thừa (59) |
| `cross.query_plan` | Tra cứu kế hoạch đã lưu | Mới, đã có xử lý đọc |

## Hệ thống và hội thoại — 9 intent

| Intent | Mục đích | Trạng thái |
|---|---|---|
| `system.confirm_action` | Xác nhận thao tác đang chờ | Mới, cần xác nhận trên UI |
| `system.forget_information` | Xóa thông tin được ghi nhớ | Mới, có handler |
| `system.general_chat` | Hội thoại/suy luận tổng quát | Kế thừa (59) |
| `system.greeting_summary` | Chào hỏi kèm tóm tắt | Kế thừa (59) |
| `system.help` | Giải thích khả năng trợ lý | Kế thừa (59) |
| `system.recall_information` | Gọi lại thông tin đã ghi nhớ | Mới, có handler |
| `system.reject_action` | Từ chối thao tác đang chờ | Mới, cần xác nhận trên UI |
| `system.remember_information` | Ghi nhớ thông tin | Mới, có handler |
| `system.undo` | Hoàn tác thao tác trước | Kế thừa (59), chưa hoàn tác thực |

## Nguồn triển khai và tài liệu liên quan

- Checkpoint và các lớp: `backend/models/checkpoints/kev/kev_intent_model_query_delete_111_aug3.joblib`.
- Các nhãn mở rộng được xử lý trong `backend/src/engine/intent_100.py`.
- Các handler đọc/giới hạn mở rộng: `backend/src/engine/expanded_intents.py`.
- Quy tắc phân biệt intent gần nhau: `backend/src/models/kev/intent_rules_100.py`.
- Định tuyến và handler nghiệp vụ cũ: `backend/src/main.py`.
- Dữ liệu, kết quả và giới hạn đánh giá: [Đánh giá AI](../ai.md).
