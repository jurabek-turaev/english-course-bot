from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from app import texts
from app.keyboards.callbacks import AdminCb, AnswerCb, PayReviewCb

PRODUCT_LABELS = {
    "listening": "🎧 Listening Marafon",
    "book": "📘 Speaking Grammar Book",
    "bundle": "🎁 Maxsus taklif",
}


def _back(kb: InlineKeyboardBuilder, section: str = "menu", arg: str = "") -> None:
    kb.button(text="⬅️ Orqaga", callback_data=AdminCb(section=section, arg=arg))


def admin_reply_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text=texts.BTN_ADMIN)
    return kb.as_markup(resize_keyboard=True, is_persistent=True)


def admin_menu_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🧾 Kutilayotgan cheklar", callback_data=AdminCb(section="pending"))
    kb.button(text="📦 Mahsulotlar", callback_data=AdminCb(section="products"))
    kb.button(text="📢 Kanallar", callback_data=AdminCb(section="channels"))
    kb.button(text="💳 Karta ma'lumotlari", callback_data=AdminCb(section="card"))
    kb.button(text="🎁 Bepul sinov (Day 1)", callback_data=AdminCb(section="trial"))
    kb.button(text="🌐 Saytlar", callback_data=AdminCb(section="sites"))
    kb.button(text="👥 Referral maqsadi", callback_data=AdminCb(section="refgoal"))
    kb.button(text="📊 Statistika", callback_data=AdminCb(section="stats"))
    kb.button(text="📁 Userlar (Excel)", callback_data=AdminCb(section="users"))
    kb.adjust(1, 2, 2, 2, 2)
    return kb.as_markup()


def back_kb(section: str = "menu", arg: str = "") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    _back(kb, section, arg)
    return kb.as_markup()


def products_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for code, label in PRODUCT_LABELS.items():
        kb.button(text=label, callback_data=AdminCb(section="product", arg=code))
    _back(kb)
    kb.adjust(1)
    return kb.as_markup()


def product_edit_kb(code: str, has_cover: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✏️ Tavsif", callback_data=AdminCb(section="desc", arg=code))
    kb.button(text="💰 Narx", callback_data=AdminCb(section="price", arg=code))
    kb.button(text="🖼 Rasmlar", callback_data=AdminCb(section="cover", arg=code))
    if has_cover:
        kb.button(
            text="🗑 Rasmlarni o'chirish", callback_data=AdminCb(section="cover_del", arg=code)
        )
    if code == "book":
        kb.button(text="📄 Kitob fayli", callback_data=AdminCb(section="bookfile", arg=code))
    kb.button(text="👁 User ko'rinishida", callback_data=AdminCb(section="preview", arg=code))
    _back(kb, "products")
    kb.adjust(2)
    return kb.as_markup()


def channels_kb(has_required: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📢 Majburiy kanal", callback_data=AdminCb(section="ch_set", arg="required"))
    kb.button(text="🎧 Marafon kanal", callback_data=AdminCb(section="ch_set", arg="marathon"))
    if has_required:
        kb.button(text="🗑 Majburiy obunani o'chirish", callback_data=AdminCb(section="ch_del"))
    _back(kb)
    kb.adjust(2, 1, 1)
    return kb.as_markup()


def edit_kb(section: str, back_section: str = "menu", arg: str = "") -> InlineKeyboardMarkup:
    """A single "edit" button plus back, for simple one-value settings."""
    kb = InlineKeyboardBuilder()
    kb.button(text="✏️ O'zgartirish", callback_data=AdminCb(section=section, arg=arg))
    _back(kb, back_section)
    kb.adjust(1)
    return kb.as_markup()


def trial_kb(has_items: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✏️ Yangilash", callback_data=AdminCb(section="trial_set"))
    if has_items:
        kb.button(text="👁 Ko'rish", callback_data=AdminCb(section="trial_preview"))
    _back(kb)
    kb.adjust(1)
    return kb.as_markup()


def sites_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🌐 1-sayt", callback_data=AdminCb(section="site", arg="1"))
    kb.button(text="🌐 2-sayt", callback_data=AdminCb(section="site", arg="2"))
    _back(kb)
    kb.adjust(2, 1)
    return kb.as_markup()


def media_collect_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="💾 Saqlash", callback_data=AdminCb(section="media_save"))
    kb.button(text="❌ Bekor qilish", callback_data=AdminCb(section="cancel"))
    kb.adjust(2)
    return kb.as_markup()


def cover_collect_kb(code: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="💾 Saqlash", callback_data=AdminCb(section="cover_save", arg=code))
    kb.button(text="❌ Bekor qilish", callback_data=AdminCb(section="cancel"))
    kb.adjust(2)
    return kb.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="❌ Bekor qilish", callback_data=AdminCb(section="cancel"))
    return kb.as_markup()


def payment_review_kb(payment_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Tasdiqlash", callback_data=PayReviewCb(action="ok", payment_id=payment_id))
    kb.button(text="❌ Rad etish", callback_data=PayReviewCb(action="no", payment_id=payment_id))
    kb.adjust(2)
    return kb.as_markup()


def answer_kb(question_id: int, answered: bool = False) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    text = "✅ Javob berilgan — yana yozish" if answered else "✍️ Javob berish"
    kb.button(text=text, callback_data=AnswerCb(question_id=question_id))
    return kb.as_markup()
