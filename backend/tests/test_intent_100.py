"""Taxonomy and runtime checks for the 100-intent expansion."""
import json
from pathlib import Path

from src.engine.intent_100 import NEW_100_INTENTS, execute_intent_100
from src.models.kev.intent_rules_100 import resolve_100_intent


def test_100_intent_corpus_has_grouped_holdouts():
    root = Path(__file__).resolve().parents[1] / "data" / "intent_100"
    rows = {
        part: [json.loads(line) for line in (root / f"kev_{part}.jsonl").read_text(encoding="utf-8").splitlines()]
        for part in ("train", "val", "test")
    }
    labels = [{item["target"]["intent"] for item in items} for items in rows.values()]
    assert labels[0] == labels[1] == labels[2]
    assert len(labels[0]) == 100
    assert NEW_100_INTENTS <= labels[0]
    keys = [{" ".join(item["input"].casefold().split()) for item in items} for items in rows.values()]
    assert not keys[0] & keys[1]
    assert not keys[0] & keys[2]
    assert not keys[1] & keys[2]


class ReadOnlyStorage:
    def list_transactions(self, user_id):
        return []

    def list_tasks(self, user_id, *, status="pending"):
        return []

    def list_records(self, collection, user_id):
        return []


def test_each_new_intent_returns_an_honest_result_without_writing():
    storage = ReadOnlyStorage()
    for intent in NEW_100_INTENTS:
        reply, data, chips = execute_intent_100(intent, {}, "u1", storage)
        assert reply
        assert isinstance(chips, list)
        assert data is None or isinstance(data, dict)
        if data and data.get("implemented") is False:
            assert "chưa" in reply.casefold()


def test_100_intent_lexical_rules_disambiguate_known_confusions():
    cases = {
        "Tỷ giá ngoại tệ cập nhật lúc này ra sao": "finance.exchange_rate",
        "Giá Ethereum trên thị trường bây giờ là gì": "finance.market_price",
        "Tôi nên phân bổ tiền đầu tư như thế nào": "finance.investment_question",
        "Bỏ quỹ mua máy ảnh của tôi": "finance.delete_saving_goal",
        "Lấy lại khoản tiền đã để dành": "finance.withdraw_savings",
        "Nhắc khi chi tiêu chạm 90 phần trăm": "finance.set_budget_alert",
        "Tôi đã dùng hết hạn mức chưa": "finance.remaining_budget",
        "Tôi muốn sửa lại khoản tiền đã ghi": "finance.update_transaction",
        "Không xác nhận, hủy đi": "system.reject_action",
        "Trước đây tôi đã chia sẻ thông tin nào": "system.recall_information",
        "Quay lại bước trước đó giúp tôi": "system.undo",
        "Phân việc làm slide cho Huy": "task.assign",
        "Tạo nhánh việc kiểm tra kết quả": "task.create_subtask",
        "Có việc gì sắp quá hạn cần giải quyết ngay không?": "task.query_deadline",
        "Những đầu việc gắn với project nào": "task.query_project",
        "Xem việc đến hạn cuối tuần này": "task.query_upcoming",
        "Ghi giùm: Xóa bỏ công việc họp nhóm dự án OnisAgent nha": "task.delete",
        "Sắp xếp lại lịch trình công việc hôm nay tránh quá tải": "task.plan_schedule",
        "Liệt kê danh sách việc tag Học tập": "task.query_by_tag",
        "Xem toàn bộ việc của dự án tốt nghiệp VKU": "task.query_by_tag",
        "Nhắc nè: liệt kê giúp tôi các việc sắp đến hạn trong 3 ngày tới giùm với": "task.query_today",
        "Tôi đã làm việc ba tiếng hôm nay": "task.record_work_session",
        "Đổi priority của task này sang cao": "task.set_priority",
    }

    for utterance, expected in cases.items():
        assert resolve_100_intent(utterance) == expected
