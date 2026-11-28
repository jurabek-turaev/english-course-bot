"""User-facing texts (Uzbek). Product descriptions/prices live in the DB and are edited by admin."""

import html
import re
from datetime import datetime, timedelta

CAPTION_LIMIT = 1024  # Telegram caption limit, counted on visible text in UTF-16 units


def visible_length(html_text: str) -> int:
    """Length Telegram counts for a caption: tags stripped, entities unescaped, UTF-16 units."""
    plain = html.unescape(re.sub(r"<[^>]+>", "", html_text))
    return len(plain.encode("utf-16-le")) // 2


def fits_caption(html_text: str) -> bool:
    return visible_length(html_text) <= CAPTION_LIMIT


TASHKENT_OFFSET = timedelta(hours=5)  # Uzbekistan has no DST


def fmt_time(utc_value: str | None) -> str:
    """DB stores UTC 'YYYY-MM-DD HH:MM:SS'; show it in Tashkent time."""
    if not utc_value:
        return ""
    local = datetime.fromisoformat(utc_value) + TASHKENT_OFFSET
    return local.strftime("%d.%m.%Y %H:%M")


def fmt_price(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


# --- Reply keyboard buttons ---
BTN_MENU = "🏠 Asosiy menyu"
BTN_ASK = "❓ Ustozga savol"
BTN_ADMIN = "🛠 Admin panel"

# --- Start / subscription ---
WELCOME = "Assalomu alaykum, <b>{name}</b>! 👋\n\n<b>English with Bekhruz</b> botiga xush kelibsiz."
SUBSCRIBE = (
    "📢 Botdan foydalanish uchun avval kanalimizga obuna bo'ling, "
    "so'ng «✅ Tekshirish» tugmasini bosing."
)
BTN_SUBSCRIBE = "📢 Kanalga o'tish"
BTN_CHECK_SUB = "✅ Tekshirish"
NOT_SUBSCRIBED_ALERT = "❗️ Siz hali kanalga obuna bo'lmagansiz."

# --- Main menu ---
MAIN_MENU = "📚 <b>Asosiy menyu</b>\n\nKerakli bo'limni tanlang 👇"
BTN_LISTENING = "🎧 Listening Marafon"
BTN_BOOK = "📘 Speaking Grammar Book"
BTN_BUNDLE = "🎁 Maxsus taklif — {price} so'm"
BTN_BACK = "⬅️ Orqaga"
UNKNOWN = "Kerakli bo'limni tanlash uchun «🏠 Asosiy menyu» tugmasini bosing."

# --- Product views ---
PRICE_LINE = "\n\n💰 Narxi: <b>{price} so'm</b>"
BTN_TRIAL = "🎁 Bir marta bepul sinab ko'rish"
BTN_BUY = "💳 {price} so'mga xarid qilish"
BTN_MARATHON_LINK = "🔗 Kanalga kirish linkini olish"
BTN_GET_BOOK = "📥 Kitobni qayta olish"
BTN_INVITE = "👥 Do'stlarni taklif qilib bepul olish"
BTN_BUY_LISTENING_ONLY = "🎧 Marafonni {price} so'mga olish"
BTN_BUY_BOOK_ONLY = "📘 Kitobni {price} so'mga olish"
BUNDLE_OWNED_ALL = "\n\n✅ Sizda barcha mahsulotlar mavjud!"
BUNDLE_HAS_BOOK = "\n\n📘 Kitob sizda allaqachon bor. Marafonni alohida xarid qilishingiz mumkin 👇"
BUNDLE_HAS_LISTENING = (
    "\n\n🎧 Siz marafon ishtirokchisisiz. Kitobni alohida xarid qilishingiz mumkin 👇"
)
OWNED_LISTENING = "\n\n✅ Siz marafon ishtirokchisisiz."
OWNED_BOOK = "\n\n✅ Kitob sizda bor."

# --- Trial ---
TRIAL_USED = "Siz bepul sinovdan allaqachon foydalangansiz."
TRIAL_UNAVAILABLE = "Bepul sinov tez orada qo'shiladi."
TRIAL_AFTER = (
    "🎧 Bu marafonning <b>1-kuni</b> edi. Yoqdimi? 🙂\n\n"
    "Marafonni davom ettirish uchun xarid qiling — to'lov tasdiqlangach "
    "sizni yopiq marafon kanaliga qo'shamiz."
)

# --- Payment ---
PAYMENT = (
    "💳 <b>To'lov</b>\n\n"
    "📦 Mahsulot: <b>{title}</b>\n"
    "💰 Summa: <b>{price} so'm</b>\n\n"
    "{card}\n\n"
    "📸 To'lovni amalga oshirgach, <b>chek rasmini</b> (yoki PDF faylini) shu yerga yuboring."
)
BTN_CANCEL = "❌ Bekor qilish"
PAYMENT_UNAVAILABLE = "To'lov vaqtincha mavjud emas. Birozdan so'ng urinib ko'ring."
PAYMENT_PENDING = "⏳ Bu mahsulot uchun chekingiz tekshirilmoqda. Iltimos, kuting."
ALREADY_OWNED = "✅ Bu mahsulot sizda allaqachon bor."
RECEIPT_INVALID = (
    "📸 Iltimos, chekni rasm yoki fayl ko'rinishida yuboring.\n"
    "Bekor qilish uchun «❌ Bekor qilish» tugmasini bosing."
)
RECEIPT_RECEIVED = (
    "✅ Chekingiz qabul qilindi va adminga yuborildi.\n"
    "⏳ Tasdiqlangandan so'ng sizga xabar beramiz."
)
CANCELLED = "❌ Bekor qilindi."
PAYMENT_APPROVED = "🎉 To'lovingiz tasdiqlandi! Rahmat."
PAYMENT_REJECTED = "❌ To'lovingiz rad etildi."

# --- Delivery ---
MARATHON_WELCOME = (
    "🎧 <b>Listening Marafon</b>ga xush kelibsiz!\n\n"
    "Quyidagi tugma orqali yopiq kanalga qo'shiling.\n"
    "⚠️ Link faqat <b>bir marta</b> ishlaydi va 24 soat amal qiladi."
)
BTN_JOIN_MARATHON = "🚀 Kanalga qo'shilish"
MARATHON_LINK_ERROR = "⏳ Kanal linki tayyorlanmoqda. Tez orada admin sizga yuboradi."
ASK_UNLOCKED = (
    "❓ Endi istalgan savolingizni ustozga yuborishingiz mumkin — "
    "pastdagi «❓ Ustozga savol» tugmasini bosing."
)
BOOK_SENT = "📘 Mana sizning kitobingiz! O'qishlaringizda omad tilaymiz!🙂"
BOOK_UNAVAILABLE = "⏳ Kitob tez orada yuboriladi."

# --- Referral ---
REFERRAL_INFO = (
    "👥 <b>Do'stlaringizni taklif qiling va kitobni bepul oling!</b>\n\n"
    "Quyidagi havolani do'stlaringizga yuboring. Havola orqali botga kirib, "
    "kanalimizga obuna bo'lgan har bir do'stingiz hisoblanadi.\n\n"
    "🎯 Kerak: <b>{goal}</b> ta do'st\n"
    "✅ Hozir: <b>{count}</b> ta\n\n"
    "🔗 Sizning havolangiz:\n{link}"
)
REFERRAL_SHARE_TEXT = (
    "📘 Speaking Grammar Book'ni bepul olish imkoniyati! English with Bekhruz botiga qo'shiling 👇"
)
BTN_SHARE = "📤 Do'stlarga yuborish"
BTN_REF_CHECK = "🔄 Tekshirish va kitobni olish"
REF_NEW = "🎉 Yangi do'stingiz qo'shildi: <b>{name}</b>\n\n✅ Jarayon: <b>{count}/{goal}</b>"
REF_GOAL_REACHED = "\n\n🎯 Maqsadga yetdingiz! Kitobni olish uchun quyidagi tugmani bosing."
REF_PROGRESS = "Hozircha {valid}/{goal} ta do'st. Yana {left} ta qoldi."
REF_GONE_NOTE = "\n({gone} ta do'stingiz kanaldan chiqib ketgan)"
REF_ALREADY = "Kitob sizda allaqachon bor ✅"
REF_REWARDED = "🎉 Tabriklaymiz! Siz {goal} ta do'stingizni taklif qildingiz."

# --- Questions to teacher ---
ASK_PROMPT = (
    "✍️ Savolingizni yozing yoki rasm / ovozli xabar / video xabar / video / fayl yuboring.\n"
    "Ustoz tez orada javob beradi."
)
ASK_SENT = "✅ Savolingiz ustozga yuborildi. Javobni shu yerda olasiz."
ASK_ONLY_MARATHON = "Bu funksiya faqat Listening Marafon ishtirokchilari uchun."
ASK_FAILED = "Savolni yuborib bo'lmadi. Birozdan so'ng qayta urinib ko'ring."
ASK_UNSUPPORTED = "Iltimos, matn, rasm, ovozli xabar, video xabar, video yoki fayl yuboring."
ANSWER_HEADER = "👨‍🏫 <b>Ustoz javobi</b> (savol #{qid}):"
