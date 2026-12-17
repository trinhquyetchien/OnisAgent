enum IntentExampleStatus {
  existing,
  readOnlyOrLimited,
  implementedReadOnly,
  notImplemented,
}

class IntentExample {
  const IntentExample(this.intent, this.example);

  final String intent;
  final String example;

  IntentExampleStatus get status {
    if (_implementedReadOnlyIntents.contains(intent)) {
      return IntentExampleStatus.implementedReadOnly;
    }
    if (_readOnlyOrLimitedIntents.contains(intent)) {
      return IntentExampleStatus.readOnlyOrLimited;
    }
    if (_notImplementedIntents.contains(intent)) {
      return IntentExampleStatus.notImplemented;
    }
    return IntentExampleStatus.existing;
  }

  String get category => switch (intent.split('.').first) {
    'finance' => 'Tài chính',
    'task' => 'Công việc',
    'cross' => 'Giao thoa',
    _ => 'Hệ thống',
  };
}

const _implementedReadOnlyIntents = {
  'finance.get_transaction',
  'task.get',
  'task.get_event',
  'task.list_reminders',
};

const _readOnlyOrLimitedIntents = {
  'finance.affordability_check',
  'finance.compare_periods',
  'finance.exchange_rate',
  'finance.investment_question',
  'finance.market_price',
  'finance.query_budget',
  'finance.query_category_total',
  'finance.query_expense',
  'finance.query_income',
  'finance.query_recurring_bills',
  'finance.query_savings_progress',
  'finance.savings_projection',
  'finance.tax_question',
  'finance.top_expenses',
  'task.estimate_workload',
  'task.external_calendar',
  'task.external_email',
  'task.find_free_time',
  'task.prioritize',
  'task.query_overdue',
  'task.query_priority',
  'task.query_project',
  'task.query_recurring',
  'task.query_upcoming',
  'task.summary',
};

const _notImplementedIntents = {
  'finance.add_saving_contribution',
  'finance.allocate_budget',
  'finance.calculate_saving_interest',
  'finance.categorize_transaction',
  'finance.check_budget_limit',
  'finance.delete_budget',
  'finance.delete_saving_goal',
  'finance.delete_transaction',
  'finance.forecast_budget',
  'finance.record_refund',
  'finance.remaining_budget',
  'finance.set_budget_alert',
  'finance.spending_trend',
  'finance.unusual_spending',
  'finance.update_saving_goal',
  'finance.update_transaction',
  'finance.withdraw_savings',
  'system.confirm_action',
  'system.forget_information',
  'system.recall_information',
  'system.reject_action',
  'system.remember_information',
  'system.undo',
  'task.assign',
  'task.break_down',
  'task.complete_reminder',
  'task.create_subtask',
  'task.delete_event',
  'task.delete_reminder',
  'task.detect_schedule_conflict',
  'task.record_work_session',
  'task.reopen',
  'task.set_deadline',
  'task.set_priority',
  'task.snooze_reminder',
  'task.update',
  'task.update_event',
  'task.update_reminder',
};

const intentExamples = <IntentExample>[
  IntentExample(
    'cross.bill_due_reminder',
    'Nhắc chuyển khoản học phí 100 nghìn ngày mai nhé',
  ),
  IntentExample(
    'cross.plan_expense_task',
    'Tính tiền quà cáp và xe cộ về quê nghỉ Tết 7 triệu',
  ),
  IntentExample('finance.add_expense', 'Mới quẹt thẻ mua giày 1 triệu 2'),
  IntentExample('finance.add_income', 'Thu về 5 triệu từ cổ tức'),
  IntentExample(
    'finance.add_saving_contribution',
    'Bỏ thêm 3 triệu vào quỹ tiết kiệm',
  ),
  IntentExample(
    'finance.affordability_check',
    'Tôi có đủ tiền mua điện thoại 8 triệu không?',
  ),
  IntentExample(
    'finance.allocate_budget',
    'Chia 5 triệu cho các khoản sinh hoạt',
  ),
  IntentExample(
    'finance.budget_plan',
    'Đặt hạn mức chi tiêu tháng này là 300 nghìn',
  ),
  IntentExample(
    'finance.calculate_saving_interest',
    'Gửi 20 triệu lãi 6 phần trăm thì được bao nhiêu?',
  ),
  IntentExample(
    'finance.categorize_transaction',
    'Chuyển khoản này sang nhóm ăn uống',
  ),
  IntentExample('finance.check_budget_limit', 'Tôi đã vượt ngân sách chưa?'),
  IntentExample(
    'finance.compare_periods',
    'So sánh chi tiêu tháng này với tháng trước',
  ),
  IntentExample(
    'finance.debt_repay',
    'Thanh toán nợ 1 triệu cho chị Lan xong rồi',
  ),
  IntentExample('finance.delete_budget', 'Bỏ ngân sách mua sắm'),
  IntentExample('finance.delete_saving_goal', 'Hủy mục tiêu mua xe'),
  IntentExample('finance.delete_transaction', 'Xóa giao dịch ăn sáng vừa rồi'),
  IntentExample('finance.exchange_rate', 'Tỷ giá USD/VND hôm nay bao nhiêu?'),
  IntentExample(
    'finance.financial_report',
    'Đánh giá sức khỏe tài chính và dòng tiền tháng vừa rồi',
  ),
  IntentExample(
    'finance.forecast_budget',
    'Với tốc độ này cuối tháng còn bao nhiêu?',
  ),
  IntentExample(
    'finance.get_balance',
    'Tháng này mình còn dư bao nhiêu sau khi trừ chi tiêu?',
  ),
  IntentExample(
    'finance.get_transaction',
    'Cho xem chi tiết khoản chi gần nhất',
  ),
  IntentExample(
    'finance.investment_question',
    'Tôi có nên mua cổ phiếu FPT không?',
  ),
  IntentExample(
    'finance.loan_installment_plan',
    'Vay 1 tỷ trong 10 năm lãi 8% mỗi năm thì tháng thứ 12 góp bao nhiêu?',
  ),
  IntentExample('finance.market_price', 'Giá vàng SJC hôm nay bao nhiêu?'),
  IntentExample('finance.pay_bill', 'Đã đóng tiền điện 3 triệu rưỡi'),
  IntentExample(
    'finance.query_budget',
    'Ngân sách ăn uống hiện đặt bao nhiêu?',
  ),
  IntentExample(
    'finance.query_category_total',
    'Tổng chi cho ăn uống là bao nhiêu?',
  ),
  IntentExample(
    'finance.query_debt',
    'Các khoản tôi cần trả nợ trong tháng này là gì?',
  ),
  IntentExample('finance.query_expense', 'Tổng chi tiêu của tôi là bao nhiêu?'),
  IntentExample('finance.query_income', 'Tổng thu nhập của tôi là bao nhiêu?'),
  IntentExample(
    'finance.query_recurring_bills',
    'Các hóa đơn định kỳ của tôi là gì?',
  ),
  IntentExample(
    'finance.query_savings_progress',
    'Quỹ tiết kiệm mua laptop đã đạt bao nhiêu?',
  ),
  IntentExample(
    'finance.query_transactions',
    'Xem lịch sử chi tiêu mua sắm tuần trước',
  ),
  IntentExample(
    'finance.record_debt',
    'Cho mẹ mượn 25 nghìn, hẹn cuối tuần trả',
  ),
  IntentExample('finance.record_refund', 'Shopee vừa hoàn lại 200 nghìn'),
  IntentExample('finance.remaining_budget', 'Tôi còn được tiêu bao nhiêu?'),
  IntentExample('finance.savings_goal', 'Tạo quỹ tiết kiệm cưới vợ 50 triệu'),
  IntentExample(
    'finance.savings_projection',
    'Nếu để dành 2 triệu mỗi tháng thì khi nào đủ 20 triệu?',
  ),
  IntentExample(
    'finance.set_budget_alert',
    'Báo khi tôi tiêu quá 80 phần trăm ngân sách',
  ),
  IntentExample('finance.spending_trend', 'Gần đây tôi tiêu nhiều hơn không?'),
  IntentExample(
    'finance.split_bill',
    'Tiền trà sữa hết 200 nghìn chia cho 2 đứa',
  ),
  IntentExample(
    'finance.tax_question',
    'Thuế thu nhập cá nhân hiện tính thế nào?',
  ),
  IntentExample('finance.top_expenses', 'Khoản chi nào lớn nhất của tôi?'),
  IntentExample('finance.transfer', 'Rút 25 nghìn từ Techcombank về ShopeePay'),
  IntentExample(
    'finance.unusual_spending',
    'Có khoản chi nào bất thường không?',
  ),
  IntentExample(
    'finance.update_budget',
    'Giảm hạn mức tổng thể xuống còn 300 nghìn',
  ),
  IntentExample(
    'finance.update_saving_goal',
    'Đổi mục tiêu tiết kiệm thành 150 triệu',
  ),
  IntentExample(
    'finance.update_transaction',
    'Sửa khoản ăn sáng thành 40 nghìn',
  ),
  IntentExample('finance.withdraw_savings', 'Rút 500 nghìn từ quỹ tiết kiệm'),
  IntentExample('system.confirm_action', 'Ừ, thực hiện đi'),
  IntentExample('system.forget_information', 'Quên thông tin vừa rồi đi'),
  IntentExample('system.general_chat', 'Kể cho tôi một câu chuyện vui'),
  IntentExample('system.greeting_summary', 'Báo cáo đầu ngày cho tôi'),
  IntentExample('system.help', 'Trợ lý này làm được những tính năng gì?'),
  IntentExample(
    'system.recall_information',
    'Tôi từng nói mục tiêu tiết kiệm là gì?',
  ),
  IntentExample('system.reject_action', 'Không, đừng làm nữa'),
  IntentExample(
    'system.remember_information',
    'Nhớ rằng lương tôi nhận ngày 15',
  ),
  IntentExample('system.undo', 'Khoản tiền vừa nhập sai rồi, xóa đi giúp tôi'),
  IntentExample('task.assign', 'Giao việc này cho Nam'),
  IntentExample('task.break_down', 'Chia nhỏ công việc làm đồ án'),
  IntentExample(
    'task.cancel',
    'Tạm hoãn việc họp nhóm dự án OnisAgent sang tuần sau',
  ),
  IntentExample(
    'task.complete',
    'Đánh dấu xong task viết tài liệu kỹ thuật backend',
  ),
  IntentExample(
    'task.complete_reminder',
    'Tôi làm việc đó rồi, tắt nhắc nhở đi',
  ),
  IntentExample('task.create', 'Thêm việc đóng học phí kỳ 1 ngày mai'),
  IntentExample(
    'task.create_recurring',
    'Nhắc tôi đọc sách 30 phút vào mỗi ngày',
  ),
  IntentExample('task.create_subtask', 'Thêm bước kiểm thử vào task này'),
  IntentExample('task.delete', 'Xóa nhiệm vụ sửa lỗi responsive trên mobile'),
  IntentExample('task.delete_event', 'Hủy lịch họp ngày mai'),
  IntentExample('task.delete_reminder', 'Hủy nhắc nhở uống nước'),
  IntentExample(
    'task.detect_schedule_conflict',
    'Lịch ngày mai có bị trùng không?',
  ),
  IntentExample(
    'task.estimate_workload',
    'Tổng khối lượng công việc tuần này là bao nhiêu?',
  ),
  IntentExample(
    'task.external_calendar',
    'Đồng bộ việc này với Google Calendar',
  ),
  IntentExample('task.external_email', 'Gửi email nhắc sếp nộp báo cáo'),
  IntentExample(
    'task.find_free_time',
    'Tôi còn khoảng trống nào trong lịch hôm nay?',
  ),
  IntentExample('task.get', 'Chi tiết task làm báo cáo'),
  IntentExample('task.get_event', 'Cuộc họp tiếp theo là gì?'),
  IntentExample('task.list_reminders', 'Tôi có những nhắc nhở nào?'),
  IntentExample(
    'task.plan_schedule',
    'Lập kế hoạch phân bổ thời gian học tập và làm việc thứ Bảy',
  ),
  IntentExample(
    'task.prioritize',
    'Sắp xếp thứ tự ưu tiên cho các việc của tôi',
  ),
  IntentExample('task.query_by_tag', 'Liệt kê danh sách việc tag AI4Life'),
  IntentExample(
    'task.query_completed',
    'Tổng hợp các mục tiêu đã đạt được trong tuần',
  ),
  IntentExample(
    'task.query_deadline',
    'Sắp tới có mốc thời gian nào quan trọng cần nhớ?',
  ),
  IntentExample('task.query_overdue', 'Việc nào đã quá hạn chót?'),
  IntentExample('task.query_priority', 'Các việc ưu tiên cao của tôi là gì?'),
  IntentExample('task.query_project', 'Các việc thuộc dự án Onis là gì?'),
  IntentExample('task.query_recurring', 'Tôi có công việc lặp lại nào?'),
  IntentExample(
    'task.query_today',
    'Còn những việc nào chưa làm xong hôm nay?',
  ),
  IntentExample('task.query_upcoming', 'Việc nào sắp đến hạn trong tuần?'),
  IntentExample('task.record_work_session', 'Tôi vừa học Java 2 tiếng'),
  IntentExample('task.reopen', 'Mở lại task vừa hoàn thành'),
  IntentExample(
    'task.reschedule',
    'Dời deadline sửa lỗi responsive sang 15 giờ chiều thứ Tư',
  ),
  IntentExample(
    'task.schedule_event',
    'Hẹn họp nhóm lab AI lúc 14 giờ chiều thứ Hai',
  ),
  IntentExample('task.search', 'Tìm lịch hẹn có tên anh Tuấn'),
  IntentExample('task.set_deadline', 'Deadline task này là thứ Sáu'),
  IntentExample('task.set_priority', 'Đặt task này mức ưu tiên cao'),
  IntentExample('task.snooze_reminder', 'Nhắc lại sau 15 phút'),
  IntentExample('task.summary', 'Tóm tắt tiến độ công việc của tôi'),
  IntentExample('task.update', 'Đổi nội dung task học Java'),
  IntentExample('task.update_event', 'Sửa lịch họp thành 10 giờ'),
  IntentExample('task.update_reminder', 'Đổi giờ nhắc sang 4 giờ'),
];
