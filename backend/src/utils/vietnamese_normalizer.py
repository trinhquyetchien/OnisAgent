"""Normalize common Vietnamese speech-recognition artifacts before intent routing."""

import re
import unicodedata
from datetime import date, datetime, time, timedelta
from decimal import Decimal

_DIGITS = {
    "khong": 0,
    "mot": 1,
    "hai": 2,
    "ba": 3,
    "bon": 4,
    "tu": 4,
    "nam": 5,
    "lam": 5,
    "sau": 6,
    "bay": 7,
    "tam": 8,
    "chin": 9,
}
_NUMBER_WORD = (
    r"(?:không|khong|một|mot|hai|ba|bốn|bon|tư|tu|năm|nam|lăm|lam|"
    r"sáu|sau|bảy|bay|tám|tam|chín|chin|mười|muoi|mươi|trăm|tram)"
)
_MONEY_UNITS = r"(?:nghìn|ngàn|nghin|ngan|k|cành|canh|củ|cu|triệu|trieu|tr|lít|lit|xị|xi)"
_FILLERS = re.compile(r"^(?:(?:ờ|à|ừm|ừ|uhm|um)\b[\s,]*)+|(?:[\s,]+(?:nhé|nha|ạ))+$", re.IGNORECASE)


def _fold(text: str) -> str:
    folded = unicodedata.normalize("NFD", text.lower())
    return re.sub(r"đ", "d", "".join(c for c in folded if unicodedata.category(c) != "Mn"))


def _spoken_number_value(text: str) -> int:
    total = 0
    group = 0
    for token in _fold(text).split():
        if token in _DIGITS:
            group += _DIGITS[token]
        elif token == "muoi":
            group = group * 10 if 0 < group < 10 else group + 10
        elif token in {"tram"}:
            group = max(group, 1) * 100
        elif token in {"nghin", "ngan", "trieu", "ty"}:
            scale = {"nghin": 1_000, "ngan": 1_000, "trieu": 1_000_000, "ty": 1_000_000_000}[token]
            total += max(group, 1) * scale
            group = 0
    return total + group


def _money_value(number: str, unit: str, suffix: str | None = None) -> int:
    normalized_unit = _fold(unit)
    amount = Decimal(number.replace(",", "."))
    multipliers = {
        "k": 1_000,
        "nghin": 1_000,
        "ngan": 1_000,
        "canh": 1_000,
        "cu": 1_000_000,
        "trieu": 1_000_000,
        "tr": 1_000_000,
        "lit": 100_000,
        "xi": 100_000,
    }
    value = amount * multipliers.get(normalized_unit, 1)
    if suffix:
        value += 500_000 if _fold(suffix) in {"ruoi", "rưỡi"} else int(suffix) * 100_000
    return int(value)


def normalize_vietnamese_text(text: str) -> str:
    """Clean transcript noise while preserving Kev's learned money-slang features."""
    normalized = re.sub(r"\s+", " ", text.strip())
    normalized = _FILLERS.sub("", normalized).strip(" ,")
    normalized = re.sub(r"([,.!?:;])", r" \1 ", normalized)
    normalized = re.sub(r"\b(\d+)\s*k\b", r"\1k", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"\b(\d+)\s*củ\b", r"\1 củ", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"\b(\d+)\s*tr\b", r"\1 triệu", normalized, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", normalized).strip()


def normalize_money_for_slots(text: str) -> str:
    """Convert slang amounts to plain VND integers for deterministic slot parsing."""
    normalized = normalize_vietnamese_text(text)

    million_units = r"(?:triệu|trieu|tr|củ|cu)"
    normalized = re.sub(
        rf"\b(\d+(?:[.,]\d+)?)\s*{million_units}\s*(rưỡi|ruoi|\d)\b",
        lambda match: str(_money_value(match.group(1), match.group(0).split()[1] if len(match.group(0).split()) > 1 else "tr", match.group(2))),
        normalized,
        flags=re.IGNORECASE,
    )

    word_amount = re.compile(
        rf"\b({_NUMBER_WORD}(?:\s+{_NUMBER_WORD}){{0,5}})\s+({_MONEY_UNITS})(?:\s+(rưỡi|ruoi))?\b",
        re.IGNORECASE,
    )

    def replace_spoken_amount(match: re.Match[str]) -> str:
        number = _spoken_number_value(match.group(1))
        unit = _fold(match.group(2))
        suffix = match.group(3)
        if unit in {"cu", "tr", "trieu"}:
            value = number * 1_000_000
            if suffix:
                value += 500_000
            return str(value)
        if unit in {"nghin", "ngan", "k", "canh"}:
            return str(number * 1_000)
        if unit in {"lit", "xi"}:
            return str(number * 100_000)
        return str(number)

    normalized = word_amount.sub(replace_spoken_amount, normalized)

    numeric_amount = re.compile(
        rf"\b(\d+(?:[.,]\d+)?)\s*({_MONEY_UNITS})\b",
        re.IGNORECASE,
    )

    def replace_numeric_amount(match: re.Match[str]) -> str:
        return str(_money_value(match.group(1), match.group(2)))

    normalized = numeric_amount.sub(replace_numeric_amount, normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def resolve_relative_deadline(
    text: str,
    current_date: date | None = None,
) -> datetime | None:
    """Resolve common Vietnamese relative dates and optional numeric clock times."""
    today = current_date or date.today()
    folded = _fold(text)
    if re.search(r"\bmai mot\b", folded):
        return None
    if re.search(r"\bcuoi thang\b", folded):
        next_month = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        deadline_date = next_month - timedelta(days=1)
    elif day_match := re.search(r"\bngay\s+(\d{1,2})\b", folded):
        day = int(day_match.group(1))
        month_start = today.replace(day=1)
        if day < today.day:
            month_start = (month_start + timedelta(days=32)).replace(day=1)
        next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
        if day > (next_month - timedelta(days=1)).day:
            return None
        deadline_date = month_start.replace(day=day)
    elif re.search(r"\b(?:tuan sau|tuan toi)\b", folded):
        deadline_date = today + timedelta(days=7 - today.weekday())
    elif re.search(r"\bcuoi tuan\b", folded):
        days_until_saturday = (5 - today.weekday()) % 7 or 7
        deadline_date = today + timedelta(days=days_until_saturday)
    elif re.search(r"\b(?:ngay mot|ngay kia)\b", folded) or re.search(r"\bmốt\b", text.lower()):
        deadline_date = today + timedelta(days=2)
    elif weekday := re.search(r"\b(?:thu\s*([2-7])|chu nhat)\b", folded):
        target_weekday = 6 if "chu nhat" in weekday.group(0) else int(weekday.group(1)) - 2
        days_ahead = (target_weekday - today.weekday()) % 7
        if days_ahead == 0 or re.search(r"\btuan sau\b", folded):
            days_ahead += 7
        deadline_date = today + timedelta(days=days_ahead)
    elif re.search(r"\b(?:hom nay|ngay nay|sang nay|chieu nay|toi nay)\b", folded):
        deadline_date = today
    elif re.search(r"\b(?:ngay mai|mai)\b", folded):
        deadline_date = today + timedelta(days=1)
    else:
        return None

    clock = re.search(r"\b(\d{1,2})(?::(\d{2})|h(\d{1,2})?| gio(?:\s*(\d{1,2}))?)\b", folded)
    if not clock:
        return datetime.combine(deadline_date, time(23, 59))
    hour = int(clock.group(1))
    minute = int(clock.group(2) or clock.group(3) or clock.group(4) or 0)
    if hour > 23 or minute > 59:
        return None
    if re.search(r"\b(?:chieu|toi)\b", folded) and 1 <= hour <= 11:
        hour += 12
    return datetime.combine(deadline_date, time(hour, minute))
