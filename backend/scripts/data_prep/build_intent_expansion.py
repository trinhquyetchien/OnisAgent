"""Build versioned intent data with template-family holdouts.

The seed lines are deliberately written by hand. Variants of the same seed stay
in one split, so validation/test do not see a prefixed copy of a train sentence.
Existing v1 splits are copied, not rewritten.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "data" / "splits"
OUTPUT = ROOT / "data" / "expanded"

# Six train seeds, one validation seed, one test seed for each new label.
SEEDS = {
    "finance.query_income": """
Tổng thu nhập của tôi là bao nhiêu
Tôi đã nhận được bao nhiêu tiền
Xem các khoản tiền vào tài khoản
Cho biết tiền lương và tiền thưởng đã ghi
Tháng này tôi thu được mấy đồng
Liệt kê nguồn thu của tôi
Tôi kiếm được bao nhiêu trong kỳ này
Các khoản thu gần đây gồm những gì
""",
    "finance.query_expense": """
Tổng chi tiêu của tôi là bao nhiêu
Tôi đã tiêu hết bao nhiêu tiền
Xem các khoản tiền đã chi
Cho biết tổng tiền ra khỏi ví
Tháng này tôi chi hết mấy đồng
Liệt kê những khoản chi gần đây
Tôi tốn bao nhiêu tiền trong kỳ này
Chi phí đã ghi nhận là bao nhiêu
""",
    "finance.query_category_total": """
Tổng chi cho ăn uống là bao nhiêu
Tôi tiêu bao nhiêu cho đi lại
Danh mục mua sắm đã tốn mấy đồng
Cho xem tổng tiền chi ở nhóm hóa đơn
Tiền dành cho giáo dục đã chi bao nhiêu
Cộng các khoản chi cà phê giúp tôi
Tháng này nhóm nhà ở hết bao nhiêu
Chi phí theo danh mục sức khỏe là bao nhiêu
""",
    "finance.query_budget": """
Ngân sách ăn uống hiện đặt bao nhiêu
Cho xem hạn mức chi tiêu của tôi
Tôi còn ngân sách mua sắm không
Các ngân sách đang có là gì
Xem mức trần chi tiêu tháng này
Hạn mức cho danh mục đi lại là bao nhiêu
Ngân sách đã thiết lập gồm những khoản nào
Tôi đã đặt giới hạn chi tiêu bao nhiêu
""",
    "finance.query_savings_progress": """
Quỹ tiết kiệm mua laptop đã đạt bao nhiêu
Tiến độ mục tiêu tiết kiệm của tôi thế nào
Xem số tiền đã tích lũy cho chuyến đi
Tôi còn thiếu bao nhiêu để đạt mục tiêu quỹ
Các mục tiêu tiết kiệm hiện tại ra sao
Cho xem phần trăm hoàn thành quỹ dự phòng
Mục tiêu mua xe đã góp được bao nhiêu
Tổng tiến độ các quỹ tiết kiệm là gì
""",
    "finance.compare_periods": """
So sánh chi tiêu tháng này với tháng trước
Thu nhập quý này khác quý trước ra sao
Đối chiếu dòng tiền hai tháng gần nhất
Chi phí tuần này tăng hay giảm so với tuần trước
Cho xem chênh lệch thu chi giữa hai kỳ
So sánh mức chi của tháng một và tháng hai
Tháng trước tiêu nhiều hơn tháng này không
Biến động tiền vào tiền ra qua các kỳ thế nào
""",
    "finance.top_expenses": """
Khoản chi nào lớn nhất của tôi
Liệt kê năm giao dịch tốn tiền nhất
Tôi tiêu nhiều nhất vào khoản nào
Xem ba khoản mua sắm có số tiền cao nhất
Giao dịch chi đắt nhất tháng này là gì
Top các khoản tiền ra lớn nhất
Khoản nào ngốn ngân sách nhiều nhất
Xếp hạng chi phí từ cao xuống thấp
""",
    "finance.query_recurring_bills": """
Các hóa đơn định kỳ của tôi là gì
Tháng này có khoản thanh toán lặp lại nào
Xem tiền điện tiền mạng đóng hàng tháng
Liệt kê phí dịch vụ tự động mỗi kỳ
Tôi còn hóa đơn thường xuyên nào chưa đóng
Các khoản phải trả cố định theo tháng
Ngày đến hạn của hóa đơn định kỳ là khi nào
Cho xem các bill lặp lại của tôi
""",
    "finance.affordability_check": """
Tôi có đủ tiền mua điện thoại 8 triệu không
Số dư hiện tại có kham nổi khoản 2 triệu không
Nếu mua laptop 15 triệu thì còn đủ tiền chứ
Kiểm tra khả năng chi trả 500 nghìn
Ví của tôi đủ thanh toán 3 triệu không
Tôi mua xe 20 triệu bây giờ có vượt số dư không
Có đủ tiền để trả khoản 1 triệu hôm nay không
Thử xem tôi có thể chi 750 nghìn không
""",
    "finance.savings_projection": """
Nếu để dành 2 triệu mỗi tháng thì khi nào đủ 20 triệu
Dự tính thời gian tiết kiệm để mua laptop
Mỗi tháng góp 500 nghìn bao lâu có 5 triệu
Lập dự phóng tích lũy quỹ trong 12 tháng
Cần dành dụm mỗi tháng bao nhiêu để đạt mục tiêu
Ước tính tiến độ tiết kiệm nếu góp đều hàng tháng
Với tốc độ tiết kiệm hiện tại bao giờ đủ tiền mua xe
Dự báo quỹ dự phòng sau một năm là bao nhiêu
""",
    "finance.tax_question": """
Thuế thu nhập cá nhân hiện tính thế nào
Giải thích mức giảm trừ gia cảnh cho tôi
Khoản thu này có phải nộp thuế không
Cách tính thuế khi nhận lương và thưởng
Quy định thuế cho freelancer là gì
Tôi cần kê khai thuế thu nhập ra sao
Thu nhập nào được miễn thuế cá nhân
Biểu thuế lũy tiến áp dụng thế nào
""",
    "finance.market_price": """
Giá vàng SJC hôm nay bao nhiêu
Giá Bitcoin hiện tại là bao nhiêu
Cho xem giá cổ phiếu FPT mới nhất
Thị giá vàng nhẫn lúc này thế nào
Giá chứng chỉ quỹ hôm nay ra sao
Cập nhật giá cổ phiếu VNM cho tôi
Một lượng vàng hiện có giá mấy đồng
Giá Ethereum trên thị trường bây giờ là gì
""",
    "finance.exchange_rate": """
Tỷ giá USD VND hôm nay bao nhiêu
Một đô la Mỹ đổi được mấy đồng Việt
Giá euro so với tiền đồng hiện tại
Cho xem tỷ giá JPY sang VND mới nhất
Đổi 100 USD theo tỷ giá hôm nay được bao nhiêu
Tỷ giá ngân hàng cho đô la là gì
Đồng won Hàn Quốc quy đổi ra VND thế nào
Tỷ giá ngoại tệ cập nhật lúc này ra sao
""",
    "finance.investment_question": """
Tôi có nên mua cổ phiếu FPT không
Nên đầu tư vào vàng hay gửi tiết kiệm
Rủi ro khi mua quỹ ETF là gì
Có nên bán Bitcoin lúc này không
Danh mục đầu tư nào phù hợp với tôi
Giải thích rủi ro đầu tư trái phiếu
Cổ phiếu ngân hàng có đáng mua không
Tôi nên phân bổ tiền đầu tư như thế nào
""",
    "task.query_overdue": """
Việc nào đã quá hạn chót
Cho xem công việc trễ deadline
Tôi có task nào bị quá hạn không
Liệt kê những việc chưa làm mà đã hết hạn
Những đầu việc nào đang trễ tiến độ
Tìm các công việc lẽ ra phải xong hôm qua
Có bao nhiêu việc đã quá hạn
Xem danh sách deadline bị lỡ
""",
    "task.query_upcoming": """
Việc nào sắp đến hạn trong tuần
Cho xem deadline bảy ngày tới
Các công việc sắp phải hoàn thành là gì
Tôi có việc gì đến hạn ngày mai
Liệt kê các task sắp tới hạn
Những đầu việc cần nộp trong vài ngày tới
Có bao nhiêu hạn chót sắp tới
Xem việc đến hạn cuối tuần này
""",
    "task.query_priority": """
Các việc ưu tiên cao của tôi là gì
Cho xem task quan trọng nhất
Liệt kê công việc mức độ khẩn cấp
Tôi có việc nào được đánh dấu ưu tiên cao
Xem đầu việc quan trọng đang chờ
Những task ưu tiên thấp gồm gì
Lọc việc theo mức độ ưu tiên
Có bao nhiêu việc gấp cần xử lý
""",
    "task.query_recurring": """
Tôi có công việc lặp lại nào
Xem danh sách thói quen hàng ngày
Các task định kỳ đang hoạt động là gì
Liệt kê việc lặp mỗi tuần
Nhắc việc thường xuyên của tôi gồm gì
Cho xem các lịch lặp lại đã tạo
Tôi đặt những việc lặp mỗi tháng nào
Công việc tái diễn hiện có ra sao
""",
    "task.query_project": """
Các việc thuộc dự án Onis là gì
Cho xem task trong dự án website
Liệt kê đầu việc của nhóm marketing
Công việc trong project AI4Life còn gì
Lọc việc theo dự án nghiên cứu
Tôi có bao nhiêu task thuộc dự án A
Xem danh sách việc của dự án mới
Những đầu việc gắn với project nào
""",
    "task.summary": """
Tóm tắt tiến độ công việc của tôi
Tổng quan số việc đang làm và đã xong
Cho báo cáo công việc tuần này
Tôi hoàn thành được bao nhiêu task
Thống kê trạng thái các đầu việc
Hiệu suất làm việc hiện tại thế nào
Xem bảng tổng hợp việc chưa xong
Tóm lược tình hình nhiệm vụ gần đây
""",
    "task.prioritize": """
Sắp xếp thứ tự ưu tiên cho các việc của tôi
Tôi nên làm công việc nào trước
Giúp tôi chọn việc quan trọng nhất để bắt đầu
Ưu tiên task theo hạn chót và mức độ gấp
Xếp lịch xử lý việc theo độ quan trọng
Đề xuất thứ tự làm các đầu việc hôm nay
Việc nào cần giải quyết trước tiên
Phân loại công việc theo mức ưu tiên giúp tôi
""",
    "task.estimate_workload": """
Tổng khối lượng công việc tuần này là bao nhiêu
Tôi cần bao nhiêu giờ để xong các task
Ước lượng thời gian hoàn thành dự án
Các việc còn lại tốn bao nhiêu công sức
Dự tính số giờ làm việc ngày mai
Khối lượng đầu việc đang chờ có nhiều không
Ước tính effort cho danh sách task
Mất bao lâu để hoàn tất tất cả công việc
""",
    "task.find_free_time": """
Tôi còn khoảng trống nào trong lịch hôm nay
Tìm giờ rảnh để họp nhóm
Có khung giờ trống chiều mai không
Lịch của tôi khi nào không có việc
Gợi ý thời điểm rảnh để học bài
Tôi có thể đặt cuộc hẹn lúc nào
Xem các khoảng thời gian chưa có lịch
Tìm slot rảnh trong tuần này
""",
    "task.external_calendar": """
Đồng bộ việc này với Google Calendar
Thêm cuộc họp vào lịch Google của tôi
Lấy các sự kiện từ Outlook Calendar
Tạo sự kiện trên lịch ngoài ứng dụng
Kết nối tài khoản lịch để xem cuộc hẹn
Xóa sự kiện trên Google Calendar giúp tôi
Liệt kê cuộc họp trong lịch Google tuần tới
Đẩy deadline sang ứng dụng lịch bên ngoài
""",
    "task.external_email": """
Gửi email nhắc sếp nộp báo cáo
Soạn và gửi thư cho khách hàng
Gửi mail thông báo deadline cho cả nhóm
Nhắn email cho Lan về cuộc họp
Hãy gửi thư điện tử theo lịch này
Gửi báo cáo qua email tới quản lý
Viết mail nhắc đối tác thanh toán
Chuyển nội dung task thành email rồi gửi
""",
    "system.general_chat": """
Kể cho tôi một câu chuyện vui
Thời tiết Đà Nẵng hôm nay thế nào
Dịch câu chào buổi sáng sang tiếng Anh
Kết quả trận bóng tối qua là gì
Gợi ý món ăn cho bữa tối
Bạn nghĩ gì về một cuốn sách hay
Tin tức công nghệ mới nhất có gì
Giải thích vì sao bầu trời có màu xanh
""",
}

PREFIXES = ("", "Onis ơi, ", "Bạn giúp mình: ", "Làm ơn cho biết: ")
REASONING = {"system.general_chat"}


def key(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    parts = {part: read_jsonl(SPLITS / f"kev_{part}.jsonl") for part in ("train", "val", "test")}
    existing = {key(r["input"]) for rows in parts.values() for r in rows}
    additions = {part: [] for part in parts}
    for label, block in SEEDS.items():
        seeds = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if len(seeds) != 8:
            raise ValueError(f"{label} needs exactly eight independent seed utterances")
        for index, sentence in enumerate(seeds):
            part = "train" if index < 6 else "val" if index == 6 else "test"
            for prefix in PREFIXES:
                utterance = prefix + (sentence if not prefix else sentence[0].lower() + sentence[1:])
                normalized = key(utterance)
                if normalized in existing:
                    raise ValueError(f"Duplicate across dataset splits: {utterance}")
                existing.add(normalized)
                additions[part].append({"input": utterance, "target": {"intent": label, "route": "REASONING_PATH" if label in REASONING else "FAST_PATH", "slots": {}}})
    for part, rows in parts.items():
        write_jsonl(OUTPUT / f"kev_{part}.jsonl", rows + additions[part])
    write_jsonl(OUTPUT / "intent_expansion_only.jsonl", [row for rows in additions.values() for row in rows])
    labels = {r["target"]["intent"] for rows in parts.values() for r in rows} | set(SEEDS)
    print(json.dumps({"old_labels": len(labels)-len(SEEDS), "new_labels": len(SEEDS), "total_labels": len(labels), "counts": {part: len(parts[part])+len(additions[part]) for part in parts}, "new_counts": {part: len(additions[part]) for part in parts}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
