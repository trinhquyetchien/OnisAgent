from datetime import date, datetime

from src.main import parse_slots_from_text
from src.models.kev.kev_pipeline import VietnameseTextNormalizer
from src.utils.vietnamese_normalizer import (
    normalize_money_for_slots,
    normalize_vietnamese_text,
    resolve_relative_deadline,
)


def test_normalizes_voice_money_slang_and_fillers():
    assert normalize_vietnamese_text("Ờ, chi 2tr5 cà phê nhé") == "chi 2tr5 cà phê"
    assert normalize_money_for_slots("Ờ, chi 2tr5 cà phê nhé") == "chi 2500000 cà phê"
    assert normalize_money_for_slots("hai củ rưỡi tiền ăn") == "2500000 tiền ăn"
    assert normalize_money_for_slots("3 củ 5") == "3500000"
    assert normalize_money_for_slots("năm mươi cành") == "50000"


def test_kev_normalizer_uses_the_same_money_normalization():
    normalizer = VietnameseTextNormalizer()

    assert normalizer.transform(["ờ chi 45k nhé"]) == ["chi 45k"]


def test_resolves_relative_task_deadlines_from_supplied_date():
    today = date(2026, 11, 30)

    assert resolve_relative_deadline("nộp báo cáo trước 17h mai", today) == datetime(2026, 12, 1, 17)
    assert resolve_relative_deadline("hoàn thành tuần sau", today) == datetime(2026, 12, 7, 23, 59)
    assert resolve_relative_deadline("không có thời hạn", today) is None


def test_task_slot_extraction_keeps_title_and_resolves_deadline():
    slots = parse_slots_from_text(
        "Nhắc tôi nộp báo cáo trước 17h mai",
        "task.create",
        current_date=date(2026, 11, 30),
    )

    assert slots["title"] == "nộp báo cáo"
    assert slots["deadline"] == "2026-12-01T17:00:00"
