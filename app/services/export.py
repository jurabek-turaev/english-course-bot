"""Users table export to Excel (.xlsx)."""

import io
from collections.abc import Sequence

import aiosqlite
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SOURCE_LABELS = {"payment": "To'lov", "referral": "Referral"}

COLUMNS: list[tuple[str, int]] = [  # (header, width)
    ("Telegram ID", 14),
    ("Username", 20),
    ("Ism", 26),
    ("Ro'yxatdan o'tgan (Toshkent)", 24),
    ("Kim taklif qilgan (ID)", 20),
    ("Bepul sinov", 12),
    ("Taklif qilgan do'stlari", 20),
    ("Listening Marafon", 18),
    ("Speaking Book", 16),
]


def users_xlsx(rows: Sequence[aiosqlite.Row]) -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Userlar"

    ws.append([header for header, _ in COLUMNS])
    header_fill = PatternFill("solid", start_color="1F4E78")
    for idx, (_, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=idx)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(idx)].width = width

    for r in rows:
        ws.append(
            [
                r["tg_id"],
                f"@{r['username']}" if r["username"] else "",
                r["full_name"],
                r["created_at_local"],
                r["referrer_id"] or "",
                "Ha" if r["trial_used"] else "",
                r["referrals"],
                SOURCE_LABELS.get(r["listening"], ""),
                SOURCE_LABELS.get(r["book"], ""),
            ]
        )

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
