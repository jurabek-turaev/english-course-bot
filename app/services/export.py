"""Users and payments export to Excel (.xlsx). All times are shown in Tashkent time."""

import io
from collections.abc import Sequence

import aiosqlite
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.texts import fmt_time

SOURCE_LABELS = {"payment": "To'lov", "referral": "Referral"}
STATUS_LABELS = {
    "pending": "⏳ Kutilmoqda",
    "approved": "✅ Tasdiqlangan",
    "rejected": "❌ Rad etilgan",
}
PRODUCT_LABELS = {
    "listening": "Listening Marafon",
    "book": "Speaking Grammar Book",
    "bundle": "Maxsus taklif",
}

USER_COLUMNS: list[tuple[str, int]] = [  # (header, width)
    ("Telegram ID", 14),
    ("Username", 20),
    ("Ism", 26),
    ("Ro'yxatdan o'tgan", 18),
    ("Kim taklif qilgan (ID)", 20),
    ("Bepul sinov", 12),
    ("Taklif qilgan do'stlari", 20),
    ("Listening Marafon", 18),
    ("Marafon olingan sana", 20),
    ("Speaking Book", 16),
    ("Kitob olingan sana", 20),
]

PAYMENT_COLUMNS: list[tuple[str, int]] = [
    ("To'lov #", 10),
    ("Telegram ID", 14),
    ("Username", 20),
    ("Ism", 26),
    ("Mahsulot", 22),
    ("Summa (so'm)", 14),
    ("Holat", 16),
    ("Chek yuborilgan", 18),
    ("Ko'rib chiqilgan", 18),
]

HEADER_FILL = PatternFill("solid", start_color="1F4E78")


def _setup_sheet(ws: Worksheet, columns: list[tuple[str, int]]) -> None:
    ws.append([header for header, _ in columns])
    for idx, (_, width) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=idx)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.freeze_panes = "A2"


def _username(value: str | None) -> str:
    return f"@{value}" if value else ""


def users_xlsx(users: Sequence[aiosqlite.Row], payments: Sequence[aiosqlite.Row]) -> bytes:
    wb = Workbook()

    ws = wb.active
    assert ws is not None
    ws.title = "Userlar"
    _setup_sheet(ws, USER_COLUMNS)
    for r in users:
        ws.append(
            [
                r["tg_id"],
                _username(r["username"]),
                r["full_name"],
                fmt_time(r["created_at"]),
                r["referrer_id"] or "",
                "Ha" if r["trial_used"] else "",
                r["referrals"],
                SOURCE_LABELS.get(r["listening"], ""),
                fmt_time(r["listening_at"]),
                SOURCE_LABELS.get(r["book"], ""),
                fmt_time(r["book_at"]),
            ]
        )
    ws.auto_filter.ref = ws.dimensions

    pws = wb.create_sheet("To'lovlar")
    _setup_sheet(pws, PAYMENT_COLUMNS)
    for p in payments:
        pws.append(
            [
                p["id"],
                p["user_id"],
                _username(p["username"]),
                p["full_name"] or "",
                PRODUCT_LABELS.get(p["product_code"], p["product_code"]),
                p["amount"],
                STATUS_LABELS.get(p["status"], p["status"]),
                fmt_time(p["created_at"]),
                fmt_time(p["reviewed_at"]),
            ]
        )
        pws.cell(row=pws.max_row, column=6).number_format = "#,##0"
    pws.auto_filter.ref = pws.dimensions

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
