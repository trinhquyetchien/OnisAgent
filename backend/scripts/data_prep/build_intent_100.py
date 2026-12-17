"""Extend the preserved 59-intent corpus to 111 labels with grouped splits."""
from __future__ import annotations

import json
from pathlib import Path

from scripts.data_prep.build_intent_expansion import OUTPUT as BASE, PREFIXES, key, read_jsonl, write_jsonl

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "intent_100"

# Six independent train utterances, one validation and one test per intent.
# These describe the request, not a claim that the corresponding API exists.
SEEDS = {
    "finance.update_transaction": "Sửa khoản ăn sáng thành 40 nghìn|Chỉnh lại số tiền giao dịch vừa ghi|Đổi mô tả khoản chi hôm qua|Cập nhật giao dịch mua sách của tôi|Tôi nhập sai tiền cà phê, sửa giúp|Thay đổi ngày của khoản chi gần nhất|Điều chỉnh số tiền giao dịch này|Tôi muốn sửa lại khoản tiền đã ghi",
    "finance.delete_transaction": "Xóa giao dịch ăn sáng vừa rồi|Bỏ khoản chi cà phê hôm qua|Gỡ giao dịch đã ghi nhầm|Xóa hẳn khoản tiền ra này|Tôi muốn xóa khoản thu sai|Loại giao dịch mua sách khỏi sổ|Xóa khoản chi gần nhất|Bỏ giao dịch không đúng này",
    "finance.get_transaction": "Cho xem chi tiết khoản chi gần nhất|Giao dịch vừa rồi là khoản nào|Mở thông tin giao dịch mua sách|Khoản thu hôm qua ghi những gì|Xem một giao dịch cụ thể|Cho tôi biết khoản tiền vào mới nhất|Chi tiết giao dịch cuối cùng ra sao|Khoản chi gần nhất là gì",
    "finance.categorize_transaction": "Chuyển khoản này sang nhóm ăn uống|Đổi danh mục giao dịch thành đi lại|Gắn khoản chi này vào mục hóa đơn|Phân loại lại khoản mua hàng vừa ghi|Khoản cà phê này thuộc chi phí ăn uống|Sửa nhóm chi tiêu cho giao dịch này|Xếp khoản này vào danh mục giáo dục|Cho khoản vừa ghi vào tiền ăn",
    "finance.record_refund": "Shopee vừa hoàn lại 200 nghìn|Ghi nhận khoản hoàn tiền từ cửa hàng|Tôi được trả lại tiền đơn hàng|Thêm khoản refund vé máy bay|Nhận lại tiền từ giao dịch bị hủy|Lưu khoản hoàn trả từ Tiki|Cửa hàng hoàn tiền mua áo cho tôi|Ghi tiền hoàn lại của đơn vừa hủy",
    "finance.spending_trend": "Gần đây tôi tiêu nhiều hơn không|Xu hướng chi tiêu ba tháng qua ra sao|Chi phí của tôi đang tăng hay giảm|Biểu đồ mức chi theo tháng thế nào|Tôi tiêu tiền ngày càng nhiều à|Phân tích xu hướng tiền ra gần đây|Mức chi có đi lên qua các kỳ không|Chi tiêu của tôi đang biến động thế nào",
    "finance.unusual_spending": "Có khoản chi nào bất thường không|Tìm giao dịch chi tiêu đột biến|Khoản nào vượt hẳn mức chi bình thường|Phát hiện khoản mua sắm lạ gần đây|Có khoản tiền ra nào đáng nghi|Chỉ ra chi phí ngoại lệ của tháng|Giao dịch nào khác thường so với mọi khi|Xem các khoản chi tăng bất thường",
    "finance.delete_budget": "Bỏ ngân sách mua sắm|Xóa hạn mức ăn uống đang đặt|Hủy ngân sách tháng này|Loại mức trần chi tiêu cũ|Tôi không dùng ngân sách đi lại nữa|Xóa kế hoạch giới hạn chi phí|Bỏ hạn mức cho danh mục giáo dục|Hủy bỏ ngân sách đã tạo",
    "finance.remaining_budget": "Tôi còn được tiêu bao nhiêu|Ngân sách ăn uống còn lại mấy đồng|Hạn mức tháng này còn bao nhiêu|Sau các khoản chi tôi còn ngân sách không|Phần ngân sách chưa dùng là bao nhiêu|Số tiền được phép tiêu tiếp là gì|Còn bao nhiêu trước khi hết ngân sách|Tôi đã dùng hết hạn mức chưa",
    "finance.check_budget_limit": "Tôi đã vượt ngân sách chưa|Chi tiêu hiện tại có quá hạn mức không|Kiểm tra ngân sách bị vượt|Tôi tiêu quá trần tháng này à|Danh mục nào đã vượt mức cho phép|Mức chi có chạm giới hạn chưa|Báo xem khoản chi vượt budget không|Ngân sách có bị quá mức rồi không",
    "finance.allocate_budget": "Chia 5 triệu cho các khoản sinh hoạt|Phân bổ ngân sách tháng này theo danh mục|Tách tiền lương cho ăn ở và đi lại|Chia khoản tiền chi tiêu thành nhiều nhóm|Gợi ý phân phối 8 triệu ngân sách|Phân chia ngân sách cho các mục tiêu|Xếp tiền dự kiến vào từng danh mục|Chia quỹ sinh hoạt theo tỷ lệ hợp lý",
    "finance.forecast_budget": "Với tốc độ này cuối tháng còn bao nhiêu|Dự báo phần ngân sách còn lại cuối kỳ|Ước tính chi tiêu tháng này có vượt trần không|Nếu giữ mức chi này ngân sách sẽ ra sao|Dự phóng hạn mức cuối tháng|Còn bao nhiêu tiền ngân sách vào ngày cuối tháng|Tính khả năng vượt ngân sách trong tháng|Dự kiến cuối kỳ còn hạn mức không",
    "finance.set_budget_alert": "Báo khi tôi tiêu quá 80 phần trăm ngân sách|Đặt cảnh báo khi gần hết hạn mức|Nhắc tôi nếu chi vượt trần|Tạo thông báo cho ngân sách ăn uống|Bật báo động chi tiêu quá mức|Thiết lập ngưỡng cảnh báo budget|Báo trước khi dùng hết ngân sách|Nhắc khi chi tiêu chạm 90 phần trăm",
    "finance.update_saving_goal": "Đổi mục tiêu tiết kiệm thành 150 triệu|Sửa số tiền cần tích lũy mua xe|Thay hạn chót của quỹ du lịch|Cập nhật mục tiêu tiết kiệm hiện tại|Tăng đích quỹ dự phòng lên 20 triệu|Điều chỉnh kế hoạch góp tiền tiết kiệm|Sửa lại mốc tiền của quỹ mua máy ảnh|Thay đổi mục tiêu tích lũy đã đặt",
    "finance.delete_saving_goal": "Hủy mục tiêu mua xe|Xóa quỹ tiết kiệm du lịch|Bỏ mục tiêu tích lũy đã tạo|Tôi không tiết kiệm mua laptop nữa|Loại mục tiêu quỹ dự phòng|Xóa hẳn kế hoạch tiết kiệm này|Hủy bỏ mục tiêu dành dụm cũ|Bỏ quỹ mua máy ảnh của tôi",
    "finance.add_saving_contribution": "Bỏ thêm 3 triệu vào quỹ tiết kiệm|Góp thêm tiền vào mục tiêu mua xe|Nạp 500 nghìn cho quỹ dự phòng|Thêm khoản tích lũy tháng này|Chuyển một triệu vào quỹ mua laptop|Ghi nhận lần góp tiền tiết kiệm|Cộng thêm 2 triệu vào mục tiêu du lịch|Tôi vừa góp thêm tiền cho quỹ",
    "finance.withdraw_savings": "Rút 500 nghìn từ quỹ tiết kiệm|Lấy bớt tiền trong mục tiêu mua xe|Trừ một triệu khỏi quỹ dự phòng|Tôi vừa rút tiền tiết kiệm|Giảm số đã góp ở quỹ du lịch|Chuyển tiền ra khỏi quỹ mua máy ảnh|Rút một phần tiền tích lũy|Lấy lại khoản tiền đã để dành",
    "finance.calculate_saving_interest": "Gửi 20 triệu lãi 6 phần trăm thì được bao nhiêu|Tính tiền lãi gửi tiết kiệm một năm|Nếu gửi ngân hàng 50 triệu lãi suất 5 phần trăm|Lãi kép hàng tháng cho khoản tiết kiệm là gì|Sau hai năm tiền gửi sinh lãi bao nhiêu|Tính lãi của khoản tiền gửi có kỳ hạn|Ước tính tiền lãi tiết kiệm 12 tháng|Gửi 10 triệu lãi suất 7 phần trăm được mấy đồng",
    "finance.delete_debt": "Xóa khoản nợ của Nam khỏi sổ nợ|Bỏ ghi nhận khoản tôi cho Lan vay|Xóa khoản vay của tôi với ngân hàng|Xóa món nợ 500 nghìn của Nam|Gỡ khoản nợ đã tất toán|Tôi muốn xóa bản ghi nợ này|Xóa khoản nợ của mẹ trong danh sách|Loại khoản vay cũ khỏi sổ theo dõi",
    "finance.query_debt_repayments": "Liệt kê lịch sử các khoản trả nợ|Tôi đã trả nợ bao nhiêu lần|Xem các lần thu hồi nợ từ Nam|Cho xem lịch sử thanh toán nợ|Những khoản trả nợ đã ghi nhận là gì|Tổng hợp lịch sử trả nợ của tôi|Hiển thị các lần trả nợ gần đây|Xem lại biên nhận thanh toán nợ",
    "finance.delete_debt_repayment": "Xóa lần trả nợ 200 nghìn cho Nam|Bỏ biên nhận trả nợ vừa ghi|Xóa khoản thanh toán nợ của Lan hôm qua|Xóa lịch sử trả nợ có mã REP-001|Loại lần thu hồi nợ này khỏi sổ|Xóa khoản trả nợ bị ghi nhầm|Xóa khoản đã trả cho Nam khỏi lịch sử|Xóa biên nhận hoàn trả nợ cũ",
    "finance.query_savings_contributions": "Liệt kê các khoản đóng góp vào quỹ tiết kiệm|Xem lịch sử nạp tiền vào mục tiêu|Tôi đã góp tiết kiệm những lần nào|Hiển thị các khoản tích lũy đã ghi|Cho xem lịch sử góp tiền vào quỹ|Các lần nạp quỹ dự phòng gồm gì|Xem khoản đóng góp tiết kiệm gần đây|Tổng hợp những lần góp quỹ tiết kiệm",
    "finance.delete_savings_contribution": "Xóa khoản góp 500 nghìn vào quỹ du lịch|Bỏ lần nạp tiền tiết kiệm vừa ghi|Xóa khoản đóng góp vào quỹ dự phòng|Xóa lịch sử góp tiền gần nhất|Loại khoản tích lũy bị ghi nhầm|Xóa lần góp tiết kiệm của tôi|Gỡ khoản nạp quỹ khỏi danh sách|Xóa khoản đóng góp có mã CONT-001",
    "finance.query_budget_alert": "Xem cảnh báo ngân sách đang bật|Liệt kê ngưỡng cảnh báo chi tiêu|Tôi đã đặt những cảnh báo ngân sách nào|Hiển thị thông báo ngân sách đã tạo|Cho xem các cảnh báo hạn mức|Danh sách cảnh báo chi tiêu của tôi|Tra cứu ngưỡng cảnh báo ngân sách|Có cảnh báo ngân sách nào đang hoạt động",
    "finance.delete_budget_alert": "Xóa cảnh báo ngân sách ăn uống|Bỏ ngưỡng cảnh báo chi tiêu vừa tạo|Xóa thông báo khi vượt hạn mức|Loại cảnh báo ngân sách đã đặt|Xóa cảnh báo chi tiêu có mã ALERT-001|Hủy cảnh báo khi chạm 80 phần trăm|Xóa ngưỡng báo động ngân sách|Bỏ cảnh báo budget đã lưu",
    "task.update": "Đổi nội dung task học Java|Sửa tên công việc làm báo cáo|Cập nhật mô tả đầu việc này|Tôi muốn chỉnh lại task vừa tạo|Thay tên nhiệm vụ sang học Python|Chỉnh sửa thông tin việc phải làm|Cập nhật nội dung công việc dự án|Sửa chi tiết task học tiếng Anh",
    "task.reopen": "Mở lại task vừa hoàn thành|Đánh dấu việc này chưa xong|Tôi cần làm lại công việc đã đóng|Khôi phục task từ trạng thái hoàn thành|Chuyển nhiệm vụ đã xong về đang làm|Việc báo cáo chưa hoàn tất, mở lại|Bỏ dấu hoàn thành của task này|Mở lại việc đã đánh dấu xong",
    "task.get": "Chi tiết task làm báo cáo|Mở công việc học Java cho tôi|Xem thông tin một nhiệm vụ cụ thể|Task vừa tạo có nội dung gì|Cho xem deadline và ghi chú của việc này|Hiện chi tiết đầu việc dự án|Công việc gần nhất được ghi thế nào|Tôi muốn xem một task cụ thể",
    "task.set_priority": "Đặt task này mức ưu tiên cao|Chuyển việc báo cáo thành khẩn cấp|Gắn ưu tiên thấp cho nhiệm vụ này|Sửa mức độ quan trọng của task|Nâng độ ưu tiên việc học Java|Đánh dấu đầu việc này là cấp bách|Hạ mức ưu tiên công việc vừa tạo|Đổi priority của task này sang cao",
    "task.set_deadline": "Deadline task này là thứ sáu|Đặt hạn chót cho công việc báo cáo|Gắn ngày đến hạn cho việc học|Thêm deadline ngày mai vào task|Thiết lập hạn nộp cho đầu việc này|Chọn thứ hai làm ngày phải xong|Ấn định hạn chót của nhiệm vụ|Cho task này hạn hoàn thành cuối tuần",
    "task.create_subtask": "Thêm bước kiểm thử vào task này|Tạo công việc con cho dự án website|Chia nhiệm vụ thành một subtask mới|Gắn bước viết tài liệu vào task chính|Thêm đầu việc phụ dưới việc làm báo cáo|Tạo bước nhỏ của công việc lớn|Bổ sung subtask chuẩn bị dữ liệu|Tạo nhánh việc kiểm tra kết quả",
    "task.assign": "Giao việc này cho Nam|Phân công task báo cáo cho Lan|Chỉ định người phụ trách nhiệm vụ|Gán đầu việc này cho thành viên nhóm|Để Minh đảm nhận task kiểm thử|Chuyển trách nhiệm việc này sang An|Đưa công việc cho đồng nghiệp xử lý|Phân việc làm slide cho Huy",
    "task.update_event": "Sửa lịch họp thành 10 giờ|Đổi giờ cuộc hẹn chiều mai|Cập nhật địa điểm sự kiện đã tạo|Chỉnh lại lịch hội thảo tuần sau|Dời cuộc họp sang phòng khác|Thay thời gian sự kiện trên lịch nội bộ|Sửa tên buổi họp nhóm|Cập nhật cuộc hẹn vừa đặt",
    "task.delete_event": "Hủy lịch họp ngày mai|Xóa sự kiện trên lịch nội bộ|Bỏ cuộc hẹn với nhóm chiều nay|Gỡ lịch hội thảo đã tạo|Tôi không họp nữa, hủy sự kiện|Xóa buổi họp khỏi lịch|Loại cuộc hẹn thứ sáu|Hủy bỏ sự kiện vừa đặt",
    "task.get_event": "Cuộc họp tiếp theo là gì|Xem thông tin cuộc hẹn ngày mai|Sự kiện vừa đặt diễn ra lúc nào|Mở chi tiết lịch họp nhóm|Cho biết địa điểm buổi họp|Lịch hẹn sắp tới với ai|Xem sự kiện kế tiếp trên lịch|Cuộc hẹn gần nhất có nội dung gì",
    "task.detect_schedule_conflict": "Lịch ngày mai có bị trùng không|Kiểm tra hai cuộc họp có đè giờ|Tôi có lịch hẹn nào chồng chéo|Phát hiện xung đột thời gian trong lịch|Có sự kiện nào diễn ra cùng lúc không|Lịch họp tuần này bị trùng giờ à|Xem các cuộc hẹn xếp chồng|Kiểm tra lịch có bị xung đột",
    "task.update_reminder": "Đổi giờ nhắc sang 4 giờ|Sửa lời nhắc uống nước|Cập nhật ngày thông báo việc này|Thay thời điểm nhắc việc đã tạo|Chỉnh lại nhắc nhở học bài|Đổi nội dung lời nhắc cũ|Sửa lịch nhắc đóng tiền điện|Cập nhật nhắc nhở hiện tại",
    "task.delete_reminder": "Hủy nhắc nhở uống nước|Xóa lời nhắc đã đặt|Bỏ thông báo học bài tối nay|Gỡ nhắc việc đóng hóa đơn|Tôi không cần nhắc việc này nữa|Hủy lịch nhắc ngày mai|Xóa reminder vừa tạo|Bỏ lời nhắc uống thuốc",
    "task.snooze_reminder": "Nhắc lại sau 15 phút|Hoãn thông báo này một giờ|Cho lời nhắc quay lại lát nữa|Tạm hoãn reminder đến chiều|Lùi nhắc nhở thêm nửa tiếng|Nhắc tôi lại vào 10 phút nữa|Snooze lời nhắc này|Để sau 20 phút hẵng nhắc",
    "task.complete_reminder": "Tôi làm việc đó rồi, tắt nhắc nhở đi|Đánh dấu lời nhắc đã hoàn tất|Tắt reminder vì tôi xong rồi|Hoàn thành nhắc việc uống nước|Ghi nhận thông báo này đã xử lý|Đóng lời nhắc đã thực hiện|Tôi đã hoàn tất việc được nhắc|Đánh dấu reminder này là xong",
    "task.break_down": "Chia nhỏ công việc làm đồ án|Tách task lớn thành các bước|Phân rã nhiệm vụ triển khai website|Liệt kê bước thực hiện dự án|Giúp tôi chia việc báo cáo thành phần nhỏ|Tạo đề xuất các bước cho công việc này|Làm rõ từng bước để hoàn thành task|Tôi nên chia nhiệm vụ này ra sao",
    "task.record_work_session": "Tôi vừa học Java 2 tiếng|Ghi nhận một giờ làm báo cáo|Lưu thời gian tập trung sáng nay|Tôi làm dự án từ 9 đến 11 giờ|Thêm buổi học Python 90 phút|Ghi phiên làm việc vừa xong|Theo dõi hai giờ làm slide|Tôi đã làm việc ba tiếng hôm nay",
    "task.query_work_session": "Liệt kê các phiên làm việc đã ghi|Tổng hợp thời gian làm việc của tôi|Xem lịch sử phiên tập trung|Cho xem các buổi làm việc gần đây|Những phiên làm việc nào đã lưu|Đọc danh sách thời gian làm việc|Xem các lần ghi nhận làm việc|Tôi đã làm việc những phiên nào",
    "task.delete_work_session": "Xóa phiên làm việc gần nhất|Bỏ bản ghi phiên tập trung hôm qua|Xóa buổi làm việc của task báo cáo|Loại phiên làm việc bị ghi nhầm|Xóa lịch sử phiên làm việc này|Gỡ phiên làm việc 60 phút khỏi danh sách|Xóa thời gian làm việc đã ghi|Xóa phiên làm việc có mã WORK-001",
    "task.list_reminders": "Tôi có những nhắc nhở nào|Liệt kê lời nhắc đang bật|Xem danh sách reminder của tôi|Có nhắc việc nào sắp tới không|Cho xem mọi thông báo đã đặt|Các lời nhắc hiện tại gồm gì|Tôi đã tạo những nhắc nhở nào|Hiện các reminder đang hoạt động",
    "system.remember_information": "Nhớ rằng lương tôi nhận ngày 15|Lưu thông tin tôi thích họp buổi sáng|Ghi nhớ mục tiêu của tôi là học Java|Hãy nhớ sở thích làm việc của tôi|Lưu một điều tôi vừa kể|Nhớ giúp tôi ngày trả lương|Bạn ghi nhớ thông tin này nhé|Đừng quên điều tôi mới nói",
    "system.forget_information": "Quên thông tin vừa rồi đi|Xóa điều bạn đã nhớ về tôi|Đừng lưu sở thích của tôi nữa|Bỏ ký ức về ngày trả lương|Quên mục tiêu tôi từng nói|Xóa thông tin cá nhân đã ghi nhớ|Tôi muốn bạn quên điều này|Bỏ dữ kiện bạn đã lưu trước đó",
    "system.recall_information": "Tôi từng nói mục tiêu tiết kiệm là gì|Bạn nhớ tôi nhận lương ngày nào không|Nhắc lại thông tin tôi đã kể|Bạn có nhớ sở thích của tôi không|Điều bạn lưu về tôi là gì|Tôi đã nói gì về kế hoạch học tập|Xem lại những điều bạn nhớ về tôi|Trước đây tôi đã chia sẻ thông tin nào",
    "system.confirm_action": "Ừ, thực hiện đi|Tôi xác nhận thao tác này|Đúng rồi, tiếp tục nhé|Đồng ý làm như vậy|Cho phép thực hiện hành động vừa đề xuất|Có, hãy tiến hành|Tôi chấp thuận thay đổi này|Xác nhận, bạn làm đi",
    "system.reject_action": "Không, đừng làm nữa|Hủy thao tác vừa đề xuất|Tôi không đồng ý thực hiện|Dừng lại, đừng ghi dữ liệu|Bỏ qua yêu cầu đó|Thôi không cần làm nữa|Từ chối hành động này|Không xác nhận, hủy đi",
    "cross.query_plan": "Xem các kế hoạch chi tiêu đã lưu|Liệt kê kế hoạch tổ chức sinh nhật của tôi|Cho tôi xem kế hoạch cùng ngân sách|Kế hoạch chi tiêu trước đây gồm gì|Tra cứu plan đã tạo cho chuyến du lịch|Tìm lại các kế hoạch có ngân sách|Xem toàn bộ kế hoạch dự chi|Plan chi tiêu đang lưu là gì",
    "cross.delete_plan": "Xóa kế hoạch chi tiêu chuyến đi|Xóa plan ngân sách sinh nhật|Bỏ kế hoạch dự chi đã tạo|Loại kế hoạch tổ chức tiệc khỏi danh sách|Xóa kế hoạch chi tiêu có mã PLAN-001|Xóa kế hoạch vừa lưu|Xóa kế hoạch mua xe khỏi danh sách|Hủy kế hoạch ngân sách cũ",
}


def main() -> None:
    if len(SEEDS) != 52:
        raise ValueError(f"Expected 52 new labels, got {len(SEEDS)}")
    parts = {name: read_jsonl(BASE / f"kev_{name}.jsonl") for name in ("train", "val", "test")}
    existing_labels = {row["target"]["intent"] for rows in parts.values() for row in rows}
    if len(existing_labels) != 59 or existing_labels & SEEDS.keys():
        raise ValueError("Expected the unchanged 59-intent base corpus")
    seen = {key(row["input"]) for rows in parts.values() for row in rows}
    additions = {name: [] for name in parts}
    for label, block in SEEDS.items():
        seeds = [item.strip() for item in block.split("|")]
        if len(seeds) != 8 or any(not seed for seed in seeds):
            raise ValueError(f"Expected eight independent utterances for {label}")
        for index, sentence in enumerate(seeds):
            part = "train" if index < 6 else "val" if index == 6 else "test"
            for prefix in PREFIXES:
                utterance = prefix + (sentence if not prefix else sentence[0].lower() + sentence[1:])
                normalized = key(utterance)
                if normalized in seen:
                    raise ValueError(f"Duplicate utterance: {utterance}")
                seen.add(normalized)
                additions[part].append({"input": utterance, "target": {"intent": label, "route": "FAST_PATH", "slots": {}}})
    for part, rows in parts.items():
        write_jsonl(OUTPUT / f"kev_{part}.jsonl", rows + additions[part])
    write_jsonl(OUTPUT / "intent_100_additions.jsonl", [row for rows in additions.values() for row in rows])
    print(json.dumps({"labels": len(existing_labels | SEEDS.keys()), "split_counts": {part: len(parts[part]) + len(additions[part]) for part in parts}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
