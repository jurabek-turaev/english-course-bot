import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import aiosqlite

from app.db.database import Database

# Products a user can actually own; "bundle" expands into these.
PRODUCT_COMPONENTS: dict[str, tuple[str, ...]] = {
    "listening": ("listening",),
    "book": ("book",),
    "bundle": ("listening", "book"),
}


class SettingKey(StrEnum):
    REQUIRED_CHANNEL_ID = "required_channel_id"
    REQUIRED_CHANNEL_TITLE = "required_channel_title"
    REQUIRED_CHANNEL_URL = "required_channel_url"
    MARATHON_CHANNEL_ID = "marathon_channel_id"
    MARATHON_CHANNEL_TITLE = "marathon_channel_title"
    CARD_INFO = "card_info"
    TRIAL_ITEMS = "trial_items"
    BOOK_ITEMS = "book_items"
    REFERRAL_GOAL = "referral_goal"
    SITE1_TITLE = "site1_title"
    SITE1_URL = "site1_url"
    SITE2_TITLE = "site2_title"
    SITE2_URL = "site2_url"


SETTING_DEFAULTS: dict[str, str] = {
    SettingKey.REFERRAL_GOAL: "10",
    SettingKey.SITE1_TITLE: "🌐 IELTS Mocks Boost",
    SettingKey.SITE2_TITLE: "🌐 ListenUp9",
}


@dataclass(slots=True, frozen=True)
class Product:
    code: str
    title: str
    description: str
    price: int
    cover_file_ids: list[str]  # 0..10 photos; stored as JSON in products.cover_file_id


@dataclass(slots=True, frozen=True)
class Payment:
    id: int
    user_id: int
    product_code: str
    amount: int
    receipt_file_id: str
    receipt_type: str
    status: str
    created_at: str


class UserRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def upsert(self, tg_id: int, username: str | None, full_name: str) -> bool:
        """Insert or refresh a user. Returns True if the user is new."""
        res = await self.db.execute(
            "INSERT INTO users (tg_id, username, full_name) VALUES (?, ?, ?) "
            "ON CONFLICT (tg_id) DO NOTHING",
            (tg_id, username, full_name),
        )
        if res.rowcount == 1:
            return True
        await self.db.execute(
            "UPDATE users SET username = ?, full_name = ? WHERE tg_id = ?",
            (username, full_name, tg_id),
        )
        return False

    async def get(self, tg_id: int) -> aiosqlite.Row | None:
        return await self.db.fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_id,))

    async def exists(self, tg_id: int) -> bool:
        return await self.db.fetchval("SELECT 1 FROM users WHERE tg_id = ?", (tg_id,)) is not None

    async def set_referrer(self, tg_id: int, referrer_id: int) -> None:
        await self.db.execute(
            "UPDATE users SET referrer_id = ? WHERE tg_id = ? AND referrer_id IS NULL",
            (referrer_id, tg_id),
        )

    async def mark_trial_used(self, tg_id: int) -> bool:
        """Atomically flips trial_used. Returns False if it was already used."""
        res = await self.db.execute(
            "UPDATE users SET trial_used = 1 WHERE tg_id = ? AND trial_used = 0", (tg_id,)
        )
        return res.rowcount == 1

    async def count(self) -> int:
        return await self.db.fetchval("SELECT COUNT(*) FROM users", default=0)

    async def count_today(self) -> int:
        # Store UTC, count by Tashkent day (UTC+5).
        return await self.db.fetchval(
            "SELECT COUNT(*) FROM users "
            "WHERE date(created_at, '+5 hours') = date('now', '+5 hours')",
            default=0,
        )

    async def export_rows(self) -> list[aiosqlite.Row]:
        return await self.db.fetchall(
            """
            SELECT u.tg_id, u.username, u.full_name,
                   u.created_at,
                   u.referrer_id, u.trial_used,
                   (SELECT COUNT(*) FROM referrals r WHERE r.referrer_id = u.tg_id) AS referrals,
                   l.source AS listening, l.created_at AS listening_at,
                   b.source AS book, b.created_at AS book_at
              FROM users u
              LEFT JOIN purchases l ON l.user_id = u.tg_id AND l.product_code = 'listening'
              LEFT JOIN purchases b ON b.user_id = u.tg_id AND b.product_code = 'book'
             ORDER BY u.created_at
            """
        )


def _parse_covers(value: str | None) -> list[str]:
    """Column holds a JSON list; older versions stored a single bare file_id."""
    if not value:
        return []
    if value.startswith("["):
        return list(json.loads(value))
    return [value]


class ProductRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _to_product(row: aiosqlite.Row) -> Product:
        return Product(
            row["code"],
            row["title"],
            row["description"],
            row["price"],
            _parse_covers(row["cover_file_id"]),
        )

    async def get(self, code: str) -> Product | None:
        row = await self.db.fetchone("SELECT * FROM products WHERE code = ?", (code,))
        return self._to_product(row) if row else None

    async def all(self) -> dict[str, Product]:
        rows = await self.db.fetchall("SELECT * FROM products")
        return {row["code"]: self._to_product(row) for row in rows}

    async def set_description(self, code: str, description: str) -> None:
        await self.db.execute(
            "UPDATE products SET description = ? WHERE code = ?", (description, code)
        )

    async def set_price(self, code: str, price: int) -> None:
        await self.db.execute("UPDATE products SET price = ? WHERE code = ?", (price, code))

    async def set_covers(self, code: str, file_ids: list[str]) -> None:
        value = json.dumps(file_ids) if file_ids else None
        await self.db.execute("UPDATE products SET cover_file_id = ? WHERE code = ?", (value, code))


class PaymentRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _to_payment(row: aiosqlite.Row) -> Payment:
        return Payment(
            row["id"],
            row["user_id"],
            row["product_code"],
            row["amount"],
            row["receipt_file_id"],
            row["receipt_type"],
            row["status"],
            row["created_at"],
        )

    async def create(
        self, user_id: int, product_code: str, amount: int, file_id: str, file_type: str
    ) -> int:
        res = await self.db.execute(
            "INSERT INTO payments (user_id, product_code, amount, receipt_file_id, receipt_type) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, product_code, amount, file_id, file_type),
        )
        assert res.lastrowid is not None
        return res.lastrowid

    async def get(self, payment_id: int) -> Payment | None:
        row = await self.db.fetchone("SELECT * FROM payments WHERE id = ?", (payment_id,))
        return self._to_payment(row) if row else None

    async def has_pending(self, user_id: int, product_code: str) -> bool:
        row = await self.db.fetchval(
            "SELECT 1 FROM payments WHERE user_id = ? AND product_code = ? AND status = 'pending'",
            (user_id, product_code),
        )
        return row is not None

    async def review(self, payment_id: int, status: str) -> bool:
        """Moves a pending payment to approved/rejected. False if it was already reviewed."""
        res = await self.db.execute(
            "UPDATE payments SET status = ?, reviewed_at = datetime('now') "
            "WHERE id = ? AND status = 'pending'",
            (status, payment_id),
        )
        return res.rowcount == 1

    async def pending(self, limit: int = 20) -> list[Payment]:
        rows = await self.db.fetchall(
            "SELECT * FROM payments WHERE status = 'pending' ORDER BY id LIMIT ?", (limit,)
        )
        return [self._to_payment(r) for r in rows]

    async def export_rows(self) -> list[aiosqlite.Row]:
        return await self.db.fetchall(
            """
            SELECT p.id, p.user_id, u.username, u.full_name, p.product_code, p.amount,
                   p.status, p.created_at, p.reviewed_at
              FROM payments p
              LEFT JOIN users u ON u.tg_id = p.user_id
             ORDER BY p.id
            """
        )

    async def stats(self) -> dict[str, tuple[int, int]]:
        """status -> (count, total amount)."""
        rows = await self.db.fetchall(
            "SELECT status, COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS total "
            "FROM payments GROUP BY status"
        )
        return {r["status"]: (r["cnt"], r["total"]) for r in rows}


class PurchaseRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def add(self, user_id: int, product_code: str, source: str) -> bool:
        res = await self.db.execute(
            "INSERT OR IGNORE INTO purchases (user_id, product_code, source) VALUES (?, ?, ?)",
            (user_id, product_code, source),
        )
        return res.rowcount == 1

    async def has(self, user_id: int, product_code: str) -> bool:
        row = await self.db.fetchval(
            "SELECT 1 FROM purchases WHERE user_id = ? AND product_code = ?",
            (user_id, product_code),
        )
        return row is not None

    async def codes(self, user_id: int) -> set[str]:
        rows = await self.db.fetchall(
            "SELECT product_code FROM purchases WHERE user_id = ?", (user_id,)
        )
        return {r["product_code"] for r in rows}

    async def stats(self) -> list[aiosqlite.Row]:
        return await self.db.fetchall(
            "SELECT product_code, source, COUNT(*) AS cnt FROM purchases "
            "GROUP BY product_code, source ORDER BY product_code, source"
        )


class ReferralRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def add(self, referred_id: int, referrer_id: int) -> bool:
        res = await self.db.execute(
            "INSERT OR IGNORE INTO referrals (referred_id, referrer_id) VALUES (?, ?)",
            (referred_id, referrer_id),
        )
        return res.rowcount == 1

    async def count(self, referrer_id: int) -> int:
        return await self.db.fetchval(
            "SELECT COUNT(*) FROM referrals WHERE referrer_id = ?", (referrer_id,), default=0
        )

    async def referred_ids(self, referrer_id: int) -> list[int]:
        rows = await self.db.fetchall(
            "SELECT referred_id FROM referrals WHERE referrer_id = ?", (referrer_id,)
        )
        return [r["referred_id"] for r in rows]

    async def total(self) -> int:
        return await self.db.fetchval("SELECT COUNT(*) FROM referrals", default=0)


class QuestionRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def create(self, user_id: int) -> int:
        res = await self.db.execute(
            "INSERT INTO teacher_questions (user_id) VALUES (?)", (user_id,)
        )
        assert res.lastrowid is not None
        return res.lastrowid

    async def set_admin_message(self, question_id: int, message_id: int) -> None:
        await self.db.execute(
            "UPDATE teacher_questions SET admin_message_id = ? WHERE id = ?",
            (message_id, question_id),
        )

    async def get(self, question_id: int) -> aiosqlite.Row | None:
        return await self.db.fetchone(
            "SELECT * FROM teacher_questions WHERE id = ?", (question_id,)
        )

    async def get_by_admin_message(self, message_id: int) -> aiosqlite.Row | None:
        return await self.db.fetchone(
            "SELECT * FROM teacher_questions WHERE admin_message_id = ?", (message_id,)
        )

    async def mark_answered(self, question_id: int) -> None:
        await self.db.execute(
            "UPDATE teacher_questions SET answered_at = datetime('now') WHERE id = ?",
            (question_id,),
        )

    async def stats(self) -> tuple[int, int]:
        """(total, unanswered)."""
        row = await self.db.fetchone(
            "SELECT COUNT(*) AS total, "
            "COALESCE(SUM(CASE WHEN answered_at IS NULL THEN 1 ELSE 0 END), 0) AS open "
            "FROM teacher_questions"
        )
        assert row is not None
        return row["total"], row["open"]


class SettingsRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def get(self, key: str, default: str | None = None) -> str | None:
        value = await self.db.fetchval("SELECT value FROM settings WHERE key = ?", (key,))
        if value is not None:
            return value
        return default if default is not None else SETTING_DEFAULTS.get(key)

    async def get_int(self, key: str, default: int | None = None) -> int | None:
        value = await self.get(key)
        try:
            return int(value) if value is not None else default
        except ValueError:
            return default

    async def get_json(self, key: str, default: Any = None) -> Any:
        value = await self.get(key)
        return json.loads(value) if value else default

    async def set(self, key: str, value: str | int) -> None:
        await self.db.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT (key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )

    async def set_json(self, key: str, value: Any) -> None:
        await self.set(key, json.dumps(value, ensure_ascii=False))

    async def delete(self, *keys: str) -> None:
        for key in keys:
            await self.db.execute("DELETE FROM settings WHERE key = ?", (key,))


class Repo:
    """All repositories in one object; injected into handlers as `repo`."""

    def __init__(self, db: Database) -> None:
        self.users = UserRepo(db)
        self.products = ProductRepo(db)
        self.payments = PaymentRepo(db)
        self.purchases = PurchaseRepo(db)
        self.referrals = ReferralRepo(db)
        self.questions = QuestionRepo(db)
        self.settings = SettingsRepo(db)
