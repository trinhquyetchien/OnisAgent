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
    assert resolve_relative_deadline("lúc 15h chiều thứ 4", today) == datetime(2026, 12, 2, 15)
    assert resolve_relative_deadline("Chủ nhật tuần này", today) == datetime(2026, 12, 6, 23, 59)
    assert resolve_relative_deadline("trước ngày 25", today) == datetime(2026, 12, 25, 23, 59)
    assert resolve_relative_deadline("cuối tháng", today) == datetime(2026, 11, 30, 23, 59)
    assert resolve_relative_deadline("không có thời hạn", today) is None


def test_task_slot_extraction_keeps_title_and_resolves_deadline():
    slots = parse_slots_from_text(
        "Nhắc tôi nộp báo cáo trước 17h mai",
        "task.create",
        current_date=date(2026, 11, 30),
    )

    assert slots["title"] == "nộp báo cáo"
    assert slots["deadline"] == "2026-12-01T17:00:00"


def test_reschedule_slot_uses_the_resolved_weekday_datetime():
    slots = parse_slots_from_text(
        "Lùi lịch mua sữa tươi cho gia đình lại sang 15h chiều thứ 4",
        "task.reschedule",
        current_date=date(2026, 11, 30),
    )

    assert slots["new_deadline"] == "2026-12-02T15:00:00"
    assert slots["title"] == "mua sữa tươi cho gia đình"


def test_bill_reminder_extracts_name_amount_and_real_due_date():
    slots = parse_slots_from_text(
        "Nhắc chuyển khoản học phí 1 xị ngày mai",
        "cross.bill_due_reminder",
        current_date=date(2026, 11, 30),
    )

    assert slots["bill_name"] == "chuyển khoản học phí"
    assert slots["amount"] == 100000
    assert slots["due_date"] == "2026-12-01T23:59:00"


def test_scheduled_event_extracts_event_name_and_datetime():
    slots = parse_slots_from_text(
        "Đặt lịch hẹn cà phê với anh Tuấn lúc 14h chiều thứ 2",
        "task.schedule_event",
        current_date=date(2026, 11, 30),
    )

    assert slots["title"] == "cà phê với anh Tuấn"
    assert slots["start_time"] == "2026-12-07T14:00:00"

    next_event = parse_slots_from_text(
        "Giúp tôi Thêm lịch hẹn đá bóng cty vào 19h tối mốt",
        "task.schedule_event",
        current_date=date(2026, 11, 30),
    )
    assert next_event["title"] == "đá bóng cty"
    assert next_event["start_time"] == "2026-12-02T19:00:00"


def test_delete_task_parses_english_action_prefix():
    slots = parse_slots_from_text(
        "Ghi giùm: Delete task gửi báo cáo tài chính cho sếp nha",
        "task.delete",
    )

    assert slots["title"] == "gửi báo cáo tài chính cho sếp"
