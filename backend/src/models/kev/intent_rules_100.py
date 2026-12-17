"""Conservative lexical disambiguation for close 100-intent pairs.

Rules require both an object and an action/query cue. They do not infer slots or
execute actions; the classifier still handles utterances outside these patterns.
"""
from __future__ import annotations

import unicodedata
import re


def _fold(text: str) -> str:
    value = unicodedata.normalize("NFD", text.casefold())
    return "".join("d" if char == "đ" else char for char in value if unicodedata.category(char) != "Mn")


def _has(text: str, *cues: str) -> bool:
    return any(cue in text for cue in cues)


def resolve_100_intent(text: str) -> str | None:
    value = _fold(text)
    if re.search(r"(?:^|[,.!?]\s*)chi\s+\d|\b(?:vua|da|moi)\s+chi\s+\d", value) and _has(value, "tien", "an", "mua", "tra", "het"):
        return "finance.add_expense"
    if _has(value, "bieu thue", "giam tru gia canh", "ke khai thue") or (_has(value, "thue thu nhap") and _has(value, "cach tinh", "quy dinh", "giai thich", "muc thue", "phai nop", "ap dung")):
        return "finance.tax_question"
    if _has(value, "hoa don", "bill") and _has(value, "lap lai", "dinh ky", "hang thang", "thuong xuyen") and _has(value, "xem", "liet ke", "nao", "con"):
        return "finance.query_recurring_bills"
    if _has(value, "du bao quy", "bao gio du tien", "bao lau co du", "du phong tich luy"):
        return "finance.savings_projection"
    if _has(value, "du tien", "kham noi", "co the chi", "du kha nang mua") and _has(value, "mua", "chi", "tra", "thanh toan"):
        return "finance.affordability_check"
    if _has(value, "xep hang", "top", "lon nhat", "cao nhat", "dat nhat") and _has(value, "chi phi", "khoan chi", "tien ra", "giao dich chi"):
        return "finance.top_expenses"
    if _has(value, "danh muc", "nhom") and _has(value, "chi phi", "da chi", "tong chi") and _has(value, "bao nhieu", "het bao nhieu", "tong"):
        return "finance.query_category_total"
    if _has(value, "thu nhap", "cac khoan thu", "nguon thu", "tien luong") and _has(value, "bao nhieu", "gom nhung", "tong", "xem") and not _has(value, "them", "vua nhan"):
        return "finance.query_income"
    if _has(value, "chi phi", "chi tieu", "cac khoan chi", "tien da chi") and _has(value, "bao nhieu", "tong", "da ghi nhan", "liet ke") and not _has(value, "them", "vua mua", "ngan sach", "han muc", "gioi han"):
        return "finance.query_expense"
    if _has(value, "deadline", "han chot") and _has(value, "sap toi", "kiem tra", "xem") and not _has(value, "dat", "thiet lap", "dieu chinh"):
        return "task.query_deadline"
    if _has(value, "xoa task", "xoa cong viec", "xoa dau viec"):
        return "task.delete"
    if _has(value, "deadline", "han chot", "cong viec", "task") and _has(value, "qua han", "bi lo", "da tre han", "het han"):
        return "task.query_overdue"
    if _has(value, "cong viec", "task", "dau viec") and _has(value, "lap lai", "tai dien", "dinh ky") and _has(value, "xem", "nao", "hien co", "danh sach"):
        return "task.query_recurring"
    if _has(value, "tom luoc", "tong quan", "tong hop", "thong ke") and _has(value, "cong viec", "nhiem vu", "dau viec", "task"):
        return "task.summary"
    if _has(value, "mat bao lau", "bao nhieu gio", "ton bao nhieu thoi gian") and _has(value, "cong viec", "task", "dau viec", "du an"):
        return "task.estimate_workload"
    if _has(value, "nhac nho", "loi nhac", "reminder"):
        if _has(value, "nhac lai sau", "hoan nhac", "snooze", "lui nhac"):
            return "task.snooze_reminder"
        if _has(value, "xoa", "huy", "bo loi nhac"):
            return "task.delete_reminder"
        if _has(value, "da lam", "hoan thanh", "tat nhac", "da xu ly"):
            return "task.complete_reminder"
        if _has(value, "doi gio", "sua", "cap nhat", "thay thoi"):
            return "task.update_reminder"
        if _has(value, "danh sach", "liet ke", "nhung", "nao", "xem"):
            return "task.list_reminders"
    if _has(value, "ngan sach", "han muc", "budget", "gioi han chi tieu"):
        if _has(value, "canh bao", "bao khi", "nhac khi", "thong bao khi"):
            return "finance.set_budget_alert"
        if _has(value, "xoa", "huy", "bo ngan sach", "bo han muc"):
            return "finance.delete_budget"
        if _has(value, "phan bo", "chia "):
            return "finance.allocate_budget"
        if _has(value, "du bao", "du phong", "cuoi thang con", "cuoi ky con"):
            return "finance.forecast_budget"
        if _has(value, "vuot", "qua muc", "cham gioi han"):
            return "finance.check_budget_limit"
        if _has(value, "con lai", "con duoc tieu", "chua dung"):
            return "finance.remaining_budget"
        if _has(value, "bao nhieu", "xem", "hien tai", "da dat", "dang co", "gom nhung"):
            return "finance.query_budget"
    if _has(value, "quy", "muc tieu tiet kiem", "muc tieu tich luy"):
        if _has(value, "rut", "lay bot", "chuyen tien ra"):
            return "finance.withdraw_savings"
        if _has(value, "gop them", "bo them", "nap", "cong them"):
            return "finance.add_saving_contribution"
        if _has(value, "huy", "xoa", "bo muc tieu"):
            return "finance.delete_saving_goal"
        if _has(value, "doi muc tieu", "sua", "cap nhat muc tieu", "thay doi muc tieu"):
            return "finance.update_saving_goal"
        if _has(value, "tien do", "phan tram", "da dat bao nhieu"):
            return "finance.query_savings_progress"
    if _has(value, "giao dich", "khoan chi", "khoan thu"):
        if _has(value, "xoa", "huy giao dich", "bo giao dich"):
            return "finance.delete_transaction"
        if _has(value, "sua", "chinh", "cap nhat giao dich", "doi mo ta"):
            return "finance.update_transaction"
        if _has(value, "danh muc", "phan loai", "nhom chi"):
            return "finance.categorize_transaction"
        if _has(value, "gan nhat", "chi tiet", "vua roi la"):
            return "finance.get_transaction"
    if _has(value, "hoan tien", "hoan lai tien", "refund"):
        return "finance.record_refund" if _has(value, "vua", "ghi", "nhan", "them", "duoc") else None
    if _has(value, "su kien", "cuoc hop", "cuoc hen", "lich hop"):
        if _has(value, "huy cuoc hen"):
            return "task.cancel"
        if _has(value, "trung", "xung dot", "chong cheo", "de gio"):
            return "task.detect_schedule_conflict"
        if _has(value, "xoa", "huy", "go lich"):
            return "task.delete_event"
        if _has(value, "sua", "doi gio", "cap nhat", "chinh lai"):
            return "task.update_event"
        if _has(value, "tiep theo", "chi tiet", "gan nhat", "thong tin"):
            return "task.get_event"
    if _has(value, "task", "cong viec", "nhiem vu", "dau viec"):
        if _has(value, "mo lai", "chua xong", "lam lai", "khoi phuc"):
            return "task.reopen"
        if _has(value, "giao viec", "giao task", "phan cong", "nguoi phu trach"):
            return "task.assign"
        if _has(value, "subtask", "viec con", "buoc nho") and _has(value, "tao", "them", "bo sung"):
            return "task.create_subtask"
        if _has(value, "deadline", "han chot", "han nop") and _has(value, "dat", "thiet lap", "them", "gan"):
            return "task.set_deadline"
        if _has(value, "uu tien") and _has(value, "dat", "doi", "gan", "nang", "ha muc"):
            return "task.set_priority"
        if _has(value, "chi tiet", "mo cong viec", "thong tin mot"):
            return "task.get"
    if _has(value, "nho rang", "ghi nho", "luu thong tin"):
        return "system.remember_information"
    if _has(value, "quen thong tin", "quen dieu", "xoa dieu ban nho"):
        return "system.forget_information"
    if _has(value, "ban nho", "tung noi", "nhac lai thong tin"):
        return "system.recall_information"
    return None
