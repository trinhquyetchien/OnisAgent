# Cách hỏi trợ lý theo từng intent

Tài liệu này là gợi ý diễn đạt, không phải câu lệnh bắt buộc. Nêu rõ đối tượng, số tiền, ngày/kỳ và chiều thao tác khi có liên quan. Kiểm tra phản hồi trong app, nhất là trước khi xác nhận thay đổi dữ liệu.

## Những intent tài chính dễ nhầm

| Intent | Câu nên hỏi | Ý nghĩa |
|---|---|---|
| `finance.record_debt` | “Ghi sổ: tôi **vay của** An 500.000 đồng” hoặc “Ghi sổ: tôi **cho** An **vay** 500.000 đồng.” | Ghi khoản nợ, chưa ghi giao dịch chi/thu và không đổi số dư. Nêu rõ ai nợ ai. |
| `finance.debt_repay` | “Tôi **trả nợ cho** An 200.000 đồng” hoặc “An **trả tôi** 200.000 đồng tiền đã vay.” | Ghi nhận tiền trả/thu hồi nợ và cập nhật dư nợ. |
| `finance.add_expense` | “Tôi **đã chi** 200.000 đồng mua đồ ăn.” | Ghi giao dịch chi, làm giảm số dư. |
| `finance.add_income` | “Tôi **nhận được** 200.000 đồng tiền lương.” | Ghi giao dịch thu, làm tăng số dư. |

Chỉ nói “ghi nợ An” chưa rõ chiều khoản nợ. Hãy nói “tôi vay của An” hoặc “tôi cho An vay”. Nếu thiếu số tiền, app cần hỏi thêm trước khi ghi.

## Tài chính

| Intent | Cách hỏi gợi ý |
|---|---|
| `finance.add_expense` | “Ghi nhận khoản chi …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.add_income` | “Ghi nhận khoản thu …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.add_saving_contribution` | “Nạp tiền vào mục tiêu tiết kiệm …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.affordability_check` | “Cho tôi biết kiểm tra khả năng chi trả theo dữ liệu đã ghi.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.allocate_budget` | “Phân bổ ngân sách …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.budget_plan` | Dựa vào số dư còn lại, lập kế hoạch chi tiêu tháng này. Tôi cần dành tiền cho tiền nhà và ăn uống, tiết kiệm 2 triệu. |
| `finance.calculate_saving_interest` | “Tính lãi tiết kiệm …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.categorize_transaction` | “Cho tôi biết phân loại giao dịch.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.check_budget_limit` | “Cho tôi biết kiểm tra vượt hạn mức ngân sách.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.compare_periods` | “Cho tôi biết so sánh các kỳ tài chính.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.debt_repay` | Tôi trả nợ cho An 200.000 đồng. |
| `finance.delete_budget` | “Xóa ngân sách …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.delete_budget_alert` | “Xóa cảnh báo ngân sách …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.delete_debt` | “Xóa khoản nợ và lịch sử trả nợ liên kết …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.delete_debt_repayment` | “Xóa một lần trả nợ và hoàn lại dư nợ …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.delete_saving_goal` | “Xóa mục tiêu tiết kiệm …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.delete_savings_contribution` | “Xóa khoản góp và điều chỉnh số dư quỹ …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.delete_transaction` | “Xóa giao dịch …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.exchange_rate` | “Cho tôi biết hỏi tỷ giá.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.financial_report` | “Cho tôi biết báo cáo, phân tích tài chính.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.forecast_budget` | “Cho tôi biết dự báo ngân sách.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.get_balance` | Số dư hiện tại của tôi là bao nhiêu? |
| `finance.get_transaction` | “Cho tôi biết xem giao dịch gần nhất đã lưu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.investment_question` | “Cho tôi biết hỏi về đầu tư.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.loan_installment_plan` | “Tính kế hoạch trả góp khoản vay …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.market_price` | “Cho tôi biết hỏi giá thị trường.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.pay_bill` | “Ghi nhận thanh toán hóa đơn …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.query_budget` | “Cho tôi biết tra cứu ngân sách đã lưu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_budget_alert` | “Cho tôi biết tra cứu cảnh báo ngân sách.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_category_total` | “Cho tôi biết tổng chi theo danh mục.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_debt` | Tôi đang nợ ai? Hoặc: Ai đang nợ tôi? |
| `finance.query_debt_repayments` | “Cho tôi biết tra cứu lịch sử trả nợ.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_expense` | Tôi đã chi những khoản nào trong tháng này? |
| `finance.query_income` | Tháng này tôi đã nhận những khoản thu nào? |
| `finance.query_recurring_bills` | “Cho tôi biết tra cứu hóa đơn định kỳ đã lưu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_savings_progress` | “Cho tôi biết tra cứu tiến độ mục tiêu tiết kiệm.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_savings_contributions` | “Cho tôi biết tra cứu lịch sử góp quỹ.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.query_transactions` | Liệt kê toàn bộ lịch sử giao dịch tháng này. |
| `finance.record_debt` | Ghi sổ: tôi vay của An 500.000 đồng. Nêu rõ ai nợ ai. |
| `finance.record_refund` | “Ghi nhận khoản hoàn tiền …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.remaining_budget` | “Cho tôi biết tra cứu ngân sách còn lại.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.savings_goal` | “Tạo mục tiêu tiết kiệm …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.savings_projection` | “Cho tôi biết ước tính lộ trình tiết kiệm.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.set_budget_alert` | “Đặt cảnh báo ngân sách …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.spending_trend` | “Cho tôi biết xem xu hướng chi tiêu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.split_bill` | “Tính chia hóa đơn …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.tax_question` | “Cho tôi biết hỏi về thuế.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.top_expenses` | “Cho tôi biết liệt kê các khoản chi lớn nhất đã ghi.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.transfer` | “Chuyển tiền …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.unusual_spending` | “Cho tôi biết phát hiện chi tiêu bất thường.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `finance.update_budget` | “Cập nhật ngân sách …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.update_saving_goal` | “Cập nhật mục tiêu tiết kiệm …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.update_transaction` | “Sửa giao dịch …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `finance.withdraw_savings` | “Rút tiền từ mục tiêu tiết kiệm …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |

## Công việc và lịch

| Intent | Cách hỏi gợi ý |
|---|---|
| `task.assign` | “Giao việc/phân công người phụ trách …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.break_down` | “Chia nhỏ công việc thành bước …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.cancel` | “Cho tôi biết hủy hoặc tạm hoãn công việc.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.complete` | “Đánh dấu công việc hoàn tất …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.complete_reminder` | “Đánh dấu lời nhắc đã xử lý …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.create` | “Tạo công việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.create_recurring` | “Tạo công việc lặp lại …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.create_subtask` | “Tạo công việc con …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.delete` | “Xóa công việc (API hiện có thể yêu cầu HITL) …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.delete_event` | “Xóa sự kiện lịch …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.delete_reminder` | “Xóa lời nhắc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.delete_work_session` | “Xóa phiên làm việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.detect_schedule_conflict` | “Cho tôi biết phát hiện xung đột lịch.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.estimate_workload` | “Cho tôi biết ước lượng khối lượng công việc.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.external_calendar` | “Cho tôi biết tương tác lịch bên ngoài.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.external_email` | “Cho tôi biết tương tác email bên ngoài.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.find_free_time` | “Cho tôi biết tìm thời gian trống.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.get` | “Cho tôi biết xem công việc theo mã.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.get_event` | “Cho tôi biết đọc sự kiện nội bộ đã lưu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.list_reminders` | “Cho tôi biết liệt kê lời nhắc đã lưu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.plan_schedule` | “Lập kế hoạch lịch làm việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.prioritize` | “Cho tôi biết sắp xếp thứ tự ưu tiên công việc.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_by_tag` | “Cho tôi biết tra cứu việc theo nhãn/dự án.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_completed` | “Cho tôi biết tra cứu việc đã hoàn thành.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_deadline` | “Cho tôi biết tra cứu deadline.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_overdue` | “Cho tôi biết tra cứu việc quá hạn.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_priority` | “Cho tôi biết liệt kê việc ưu tiên cao.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_project` | “Cho tôi biết tra cứu công việc theo dự án.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_recurring` | “Cho tôi biết tra cứu công việc định kỳ.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_today` | “Cho tôi biết tra cứu việc hôm nay.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_upcoming` | “Cho tôi biết tra cứu việc sắp đến hạn.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.query_work_session` | “Cho tôi biết tra cứu phiên làm việc.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.record_work_session` | “Ghi nhận phiên làm việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.reopen` | “Mở lại công việc đã hoàn tất …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.reschedule` | “Dời deadline/lịch công việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.schedule_event` | “Tạo sự kiện/cuộc hẹn …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.search` | “Cho tôi biết tìm công việc theo từ khóa.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.set_deadline` | “Đặt deadline cho công việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.set_priority` | “Đặt mức ưu tiên …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.snooze_reminder` | “Hoãn lời nhắc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.summary` | “Cho tôi biết tóm tắt tình hình công việc.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `task.update` | “Cập nhật công việc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.update_event` | “Cập nhật sự kiện lịch …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `task.update_reminder` | “Cập nhật lời nhắc …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |

## Giao thoa

| Intent | Cách hỏi gợi ý |
|---|---|
| `cross.bill_due_reminder` | “Cho tôi biết nhắc hạn hóa đơn, có thể kèm số tiền.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `cross.delete_plan` | “Xóa kế hoạch đã lưu …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `cross.plan_expense_task` | “Lập kế hoạch công việc gắn chi phí …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `cross.query_plan` | “Cho tôi biết tra cứu kế hoạch đã lưu.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |

## Hệ thống và hội thoại

| Intent | Cách hỏi gợi ý |
|---|---|
| `system.confirm_action` | Bấm Xác nhận trên thẻ thao tác đang chờ sau khi kiểm tra nội dung. |
| `system.forget_information` | “Xóa thông tin được ghi nhớ …” Nêu rõ tên đối tượng, giá trị/số tiền và thời gian nếu có; xác nhận thao tác khi app yêu cầu. |
| `system.general_chat` | “Cho tôi biết hội thoại/suy luận tổng quát.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `system.greeting_summary` | “Cho tôi biết chào hỏi kèm tóm tắt.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `system.help` | “Cho tôi biết giải thích khả năng trợ lý.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `system.recall_information` | “Cho tôi biết gọi lại thông tin đã ghi nhớ.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `system.reject_action` | Bấm Hủy trên thao tác đang chờ xác nhận. |
| `system.remember_information` | “Cho tôi biết ghi nhớ thông tin.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |
| `system.undo` | “Cho tôi biết hoàn tác thao tác trước.” Thêm đối tượng, danh mục hoặc khoảng thời gian nếu cần lọc. |

## Mẹo chung

- Ghi chi: dùng “đã chi”, “mua”, “thanh toán”; nêu số tiền và nội dung.
- Ghi nợ: nói “tôi vay của A” hoặc “tôi cho A vay”. Trả nợ: nói “tôi trả nợ cho A” hoặc “A trả tôi”, kèm số tiền.
- Tra cứu: phân biệt rõ khoản chi, khoản thu, toàn bộ giao dịch, khoản nợ và lịch sử trả nợ.
- Sửa/xóa: nêu đúng đối tượng và giá trị/ngày để tránh chọn nhầm.
- Tài liệu này bao phủ 111 intent trong [danh mục hiện tại](intent-catalog-current.md); câu mẫu là hướng dẫn, không đảm bảo mọi intent đã kết nối dữ liệu ngoài hoặc hoàn thiện như nhau.
