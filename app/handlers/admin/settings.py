"""Admin-editable content: products, channels, card, trial lesson, sites, referral goal."""

import html
import logging

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, MessageOriginChannel

from app import texts
from app.db.repositories import Repo, SettingKey
from app.handlers.admin.common import show
from app.keyboards import admin as kb
from app.keyboards.admin import PRODUCT_LABELS
from app.keyboards.callbacks import AdminCb
from app.services.media import MediaItem, item_from_message, send_items
from app.services.subscription import clear_cache
from app.states import AdminStates
from app.texts import fmt_price
from app.ui import send_product

log = logging.getLogger(__name__)
router = Router(name="admin.settings")

DESCRIPTION_LIMIT = 3500
MAX_COVERS = 10  # Telegram album limit

# Media items are buffered here (not in FSM data): albums arrive as parallel updates and
# read-modify-write of FSM data would lose items. list.append is atomic in asyncio.
media_buffer: dict[int, list[MediaItem]] = {}

MEDIA_TARGETS = {
    SettingKey.TRIAL_ITEMS: "🎁 Bepul sinov (Day 1)",
    SettingKey.BOOK_ITEMS: "📄 Kitob fayli",
}


def section(name: str):  # small helper for readability
    return AdminCb.filter(F.section == name)


# ───────────────────────────── Products ─────────────────────────────


async def product_text(repo: Repo, code: str) -> str:
    product = await repo.products.get(code)
    assert product is not None
    lines = [
        f"<b>{PRODUCT_LABELS[code]}</b>\n",
        f"💰 Narx: <b>{fmt_price(product.price)} so'm</b>",
        f"🖼 Rasmlar: {len(product.cover_file_ids) or "yo'q"}"
        + (" ta" if product.cover_file_ids else ""),
    ]
    if code == "book":
        items = await repo.settings.get_json(SettingKey.BOOK_ITEMS, default=[])
        lines.append(f"📄 Kitob fayllari: {len(items)} ta")
    lines.append(f"\n📝 <b>Tavsif:</b>\n{product.description}")
    return "\n".join(lines)


async def send_product_admin(bot: Bot, repo: Repo, chat_id: int, code: str) -> None:
    product = await repo.products.get(code)
    assert product is not None
    await bot.send_message(
        chat_id,
        await product_text(repo, code),
        reply_markup=kb.product_edit_kb(code, bool(product.cover_file_ids)),
    )


@router.callback_query(section("products"))
async def products(callback: CallbackQuery, bot: Bot) -> None:
    await callback.answer()
    await show(callback, bot, "📦 <b>Mahsulotni tanlang:</b>", kb.products_kb())


@router.callback_query(section("product"))
async def product(callback: CallbackQuery, callback_data: AdminCb, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    code = callback_data.arg
    p = await repo.products.get(code)
    assert p is not None
    await show(
        callback,
        bot,
        await product_text(repo, code),
        kb.product_edit_kb(code, bool(p.cover_file_ids)),
    )


@router.callback_query(section("preview"))
async def product_preview(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, repo: Repo
) -> None:
    await callback.answer()
    uid = callback.from_user.id
    code = callback_data.arg
    await _delete(callback.message)
    # Same screen the user sees, but "Orqaga" returns to the admin product page.
    back = AdminCb(section="preview_back", arg=code).pack()
    await send_product(bot, repo, uid, uid, code, back_data=back)


@router.callback_query(section("preview_back"))
async def product_preview_back(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, repo: Repo
) -> None:
    await callback.answer()
    await _delete(callback.message)
    await send_product_admin(bot, repo, callback.from_user.id, callback_data.arg)


async def _delete(message: object) -> None:
    if isinstance(message, Message):
        try:
            await message.delete()
        except TelegramAPIError:
            pass


@router.callback_query(section("desc"))
async def ask_description(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, state: FSMContext
) -> None:
    await state.set_state(AdminStates.product_desc)
    await state.update_data(code=callback_data.arg)
    await callback.answer()
    await show(
        callback,
        bot,
        "✏️ Yangi tavsifni yuboring.\n\n"
        "• Formatlash (qalin, kursiv, link) saqlanadi.\n"
        f"• Maksimal {DESCRIPTION_LIMIT} belgi.\n"
        "• Mahsulotda rasm bo'lsa va tavsif ~1000 belgidan qisqa bo'lsa, "
        "u rasm ostida chiqadi.",
        kb.cancel_kb(),
    )


@router.message(AdminStates.product_desc, F.text)
async def save_description(message: Message, bot: Bot, repo: Repo, state: FSMContext) -> None:
    text = message.html_text
    if len(text) > DESCRIPTION_LIMIT:
        await message.answer(f"❗️ Juda uzun ({len(text)} belgi). Qisqaroq yuboring.")
        return
    code = (await state.get_data())["code"]
    await state.clear()
    await repo.products.set_description(code, text)
    note = ""
    # ~60 chars reserve for the price line appended under the description.
    if texts.visible_length(text) > texts.CAPTION_LIMIT - 60:
        note = (
            "\n\n⚠️ Tavsif uzun: Telegram rasm ostiga ko'pi bilan 1024 belgi qo'yishga ruxsat "
            "beradi. Shuning uchun rasm va tavsif alohida xabarlarda chiqadi. Bitta xabarda "
            "chiqishi uchun tavsifni qisqartiring."
        )
    await message.answer("✅ Tavsif saqlandi." + note)
    await send_product_admin(bot, repo, message.chat.id, code)


@router.callback_query(section("price"))
async def ask_price(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, state: FSMContext
) -> None:
    await state.set_state(AdminStates.product_price)
    await state.update_data(code=callback_data.arg)
    await callback.answer()
    await show(callback, bot, "💰 Yangi narxni so'mda yuboring (masalan: 59000).", kb.cancel_kb())


@router.message(AdminStates.product_price, F.text)
async def save_price(message: Message, bot: Bot, repo: Repo, state: FSMContext) -> None:
    raw = (message.text or "").replace(" ", "").replace(",", "")
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer("❗️ Faqat musbat son yuboring, masalan: 59000")
        return
    code = (await state.get_data())["code"]
    await state.clear()
    await repo.products.set_price(code, int(raw))
    await message.answer("✅ Narx saqlandi.")
    await send_product_admin(bot, repo, message.chat.id, code)


@router.callback_query(section("cover"))
async def ask_cover(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, state: FSMContext
) -> None:
    media_buffer[callback.from_user.id] = []
    await state.set_state(AdminStates.product_cover)
    await state.update_data(code=callback_data.arg)
    await callback.answer()
    await show(
        callback,
        bot,
        f"🖼 Mahsulot uchun 1–{MAX_COVERS} ta rasm yuboring (rasm sifatida, fayl emas). "
        "Albom qilib birdaniga yuborsangiz ham bo'ladi.\n\n"
        "• 1 ta rasm: tavsif rasm ostida, tugmalar bilan bitta xabarda chiqadi.\n"
        "• Bir nechta rasm: avval albom, keyin tavsif va tugmalar chiqadi "
        "(Telegram albomga tugma qo'shishga ruxsat bermaydi).\n\n"
        "Tugagach «💾 Saqlash» ni bosing. Eski rasmlar almashtiriladi.",
        kb.cover_collect_kb(callback_data.arg),
    )


@router.message(AdminStates.product_cover, F.photo)
async def collect_cover(message: Message, state: FSMContext) -> None:
    item = item_from_message(message)
    assert item is not None
    items = media_buffer.setdefault(message.chat.id, [])
    if len(items) >= MAX_COVERS:
        await message.answer(f"❗️ Ko'pi bilan {MAX_COVERS} ta rasm bo'ladi.")
        return
    items.append(item)
    code = (await state.get_data()).get("code", "")
    await message.answer(
        f"✅ Rasm qo'shildi ({len(items)} ta).", reply_markup=kb.cover_collect_kb(code)
    )


@router.callback_query(section("cover_save"))
async def save_covers(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, repo: Repo, state: FSMContext
) -> None:
    items = media_buffer.pop(callback.from_user.id, None) or []
    file_ids = [i["file_id"] for i in items if i["type"] == "photo" and i["file_id"]]
    if not file_ids:
        await callback.answer("Hali rasm yuborilmadi.", show_alert=True)
        return
    await state.clear()
    await repo.products.set_covers(callback_data.arg, file_ids)
    await callback.answer(f"✅ {len(file_ids)} ta rasm saqlandi")
    await send_product_admin(bot, repo, callback.from_user.id, callback_data.arg)


@router.callback_query(section("cover_del"))
async def delete_cover(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, repo: Repo
) -> None:
    await repo.products.set_covers(callback_data.arg, [])
    await callback.answer("🗑 Rasmlar o'chirildi")
    await show(
        callback,
        bot,
        await product_text(repo, callback_data.arg),
        kb.product_edit_kb(callback_data.arg, False),
    )


# ───────────────────────────── Media lists (trial, book) ─────────────────────────────


async def start_media(
    callback: CallbackQuery, bot: Bot, state: FSMContext, key: SettingKey
) -> None:
    media_buffer[callback.from_user.id] = []
    await state.set_state(AdminStates.media)
    await state.update_data(media_key=str(key))
    await callback.answer()
    await show(
        callback,
        bot,
        f"<b>{MEDIA_TARGETS[key]}</b>\n\n"
        "Kontentni ketma-ket yuboring yoki kanaldan forward qiling: video, PDF/fayl, rasm, "
        "audio yoki matn. Userga aynan shu tartibda yuboriladi.\n\n"
        "Tugagach «💾 Saqlash» ni bosing. Eski kontent to'liq almashtiriladi.",
        kb.media_collect_kb(),
    )


@router.callback_query(section("bookfile"))
async def book_file(callback: CallbackQuery, bot: Bot, state: FSMContext) -> None:
    await start_media(callback, bot, state, SettingKey.BOOK_ITEMS)


@router.callback_query(section("trial_set"))
async def trial_set(callback: CallbackQuery, bot: Bot, state: FSMContext) -> None:
    await start_media(callback, bot, state, SettingKey.TRIAL_ITEMS)


@router.message(AdminStates.media)
async def collect_media(message: Message) -> None:
    item = item_from_message(message)
    if item is None:
        await message.answer("❗️ Bu turdagi xabar qo'llab-quvvatlanmaydi.")
        return
    items = media_buffer.setdefault(message.chat.id, [])
    items.append(item)
    await message.answer(f"✅ Qo'shildi ({len(items)} ta).", reply_markup=kb.media_collect_kb())


@router.callback_query(section("media_save"))
async def save_media(callback: CallbackQuery, bot: Bot, repo: Repo, state: FSMContext) -> None:
    items = media_buffer.get(callback.from_user.id) or []
    if not items:
        await callback.answer("Hali hech narsa yuborilmadi.", show_alert=True)
        return
    key = (await state.get_data()).get("media_key")
    if key is None:
        await callback.answer("Sessiya eskirgan, qaytadan boshlang.", show_alert=True)
        return
    media_buffer.pop(callback.from_user.id, None)
    await state.clear()
    await repo.settings.set_json(key, items)
    await callback.answer("Saqlandi")
    await show(callback, bot, f"✅ Saqlandi: {len(items)} ta element.", kb.back_kb())


# ───────────────────────────── Trial ─────────────────────────────


@router.callback_query(section("trial"))
async def trial(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    items = await repo.settings.get_json(SettingKey.TRIAL_ITEMS, default=[])
    text = (
        "🎁 <b>Bepul sinov (Day 1)</b>\n\n"
        f"Hozir: <b>{len(items)}</b> ta element.\n\n"
        "User «Bir marta bepul sinab ko'rish» ni bosganda shu kontent yuboriladi."
    )
    await show(callback, bot, text, kb.trial_kb(bool(items)))


@router.callback_query(section("trial_preview"))
async def trial_preview(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    items = await repo.settings.get_json(SettingKey.TRIAL_ITEMS, default=[])
    await send_items(bot, callback.from_user.id, items)


# ───────────────────────────── Channels ─────────────────────────────


async def channels_text(repo: Repo) -> str:
    req_title = await repo.settings.get(SettingKey.REQUIRED_CHANNEL_TITLE)
    req_id = await repo.settings.get(SettingKey.REQUIRED_CHANNEL_ID)
    req_url = await repo.settings.get(SettingKey.REQUIRED_CHANNEL_URL)
    mar_title = await repo.settings.get(SettingKey.MARATHON_CHANNEL_TITLE)
    mar_id = await repo.settings.get(SettingKey.MARATHON_CHANNEL_ID)

    def line(title: str | None, chat_id: str | None) -> str:
        if not chat_id:
            return "❌ sozlanmagan"
        return f"<b>{html.escape(title or '')}</b> (<code>{chat_id}</code>)"

    return (
        "📢 <b>Kanallar</b>\n\n"
        f"<b>Majburiy obuna:</b> {line(req_title, req_id)}\n"
        + (f"🔗 {req_url}\n" if req_url else "")
        + f"\n<b>Marafon (yopiq) kanal:</b> {line(mar_title, mar_id)}\n\n"
        "<i>Bot ikkala kanalda ham admin bo'lishi va «Invite users via link» "
        "huquqiga ega bo'lishi kerak.</i>"
    )


@router.callback_query(section("channels"))
async def channels(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    has_required = await repo.settings.get(SettingKey.REQUIRED_CHANNEL_ID) is not None
    await show(callback, bot, await channels_text(repo), kb.channels_kb(has_required))


@router.callback_query(section("ch_set"))
async def ask_channel(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, state: FSMContext
) -> None:
    await state.set_state(AdminStates.channel)
    await state.update_data(kind=callback_data.arg)
    await callback.answer()
    name = "majburiy obuna" if callback_data.arg == "required" else "marafon"
    await show(
        callback,
        bot,
        f"📢 <b>{name.capitalize()} kanalini sozlash</b>\n\n"
        "1. Botni kanalga <b>admin</b> qiling («Invite users via link» huquqi bilan).\n"
        "2. Kanaldan istalgan postni shu yerga <b>forward</b> qiling "
        "yoki kanal ID (<code>-100...</code>) / <code>@username</code> yuboring.",
        kb.cancel_kb(),
    )


def _channel_ref(message: Message) -> int | str | None:
    origin = message.forward_origin
    if isinstance(origin, MessageOriginChannel):
        return origin.chat.id
    text = (message.text or "").strip()
    if text.lstrip("-").isdigit():
        return int(text)
    if text.startswith("@"):
        return text
    if text.startswith("https://t.me/") and "+" not in text:
        return "@" + text.removeprefix("https://t.me/").strip("/")
    return None


@router.message(AdminStates.channel)
async def save_channel(message: Message, bot: Bot, repo: Repo, state: FSMContext) -> None:
    ref = _channel_ref(message)
    if ref is None:
        await message.answer("❗️ Kanaldan post forward qiling yoki ID / @username yuboring.")
        return
    try:
        chat = await bot.get_chat(ref)
        me = await bot.me()
        member = await bot.get_chat_member(chat.id, me.id)
    except TelegramAPIError as e:
        await message.answer(
            f"❗️ Kanal topilmadi yoki bot unga qo'shilmagan:\n<code>{html.escape(str(e))}</code>"
        )
        return
    if chat.type not in (ChatType.CHANNEL, ChatType.SUPERGROUP):
        await message.answer("❗️ Bu kanal emas.")
        return
    if (
        member.status != ChatMemberStatus.ADMINISTRATOR
        and member.status != ChatMemberStatus.CREATOR
    ):
        await message.answer("❗️ Bot bu kanalda admin emas. Avval admin qiling.")
        return
    if not getattr(member, "can_invite_users", True):
        await message.answer("❗️ Botga «Invite users via link» huquqini bering.")
        return

    kind = (await state.get_data()).get("kind")
    title = chat.title or str(chat.id)
    if kind == "required":
        if chat.username:
            url = f"https://t.me/{chat.username}"
        else:
            try:
                url = chat.invite_link or await bot.export_chat_invite_link(chat.id)
            except TelegramAPIError as e:
                await message.answer(f"❗️ Kanal linkini olib bo'lmadi: {html.escape(str(e))}")
                return
        await repo.settings.set(SettingKey.REQUIRED_CHANNEL_ID, chat.id)
        await repo.settings.set(SettingKey.REQUIRED_CHANNEL_TITLE, title)
        await repo.settings.set(SettingKey.REQUIRED_CHANNEL_URL, url)
        clear_cache()
    else:
        await repo.settings.set(SettingKey.MARATHON_CHANNEL_ID, chat.id)
        await repo.settings.set(SettingKey.MARATHON_CHANNEL_TITLE, title)

    await state.clear()
    await message.answer(
        await channels_text(repo),
        reply_markup=kb.channels_kb(
            kind == "required" or bool(await repo.settings.get(SettingKey.REQUIRED_CHANNEL_ID))
        ),
    )


@router.callback_query(section("ch_del"))
async def delete_required_channel(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await repo.settings.delete(
        SettingKey.REQUIRED_CHANNEL_ID,
        SettingKey.REQUIRED_CHANNEL_TITLE,
        SettingKey.REQUIRED_CHANNEL_URL,
    )
    clear_cache()
    await callback.answer("Majburiy obuna o'chirildi")
    await show(callback, bot, await channels_text(repo), kb.channels_kb(False))


# ───────────────────────────── Card ─────────────────────────────


@router.callback_query(section("card"))
async def card(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    current = await repo.settings.get(SettingKey.CARD_INFO) or "❌ sozlanmagan"
    text = (
        "💳 <b>Karta ma'lumotlari</b>\n\n"
        f"{current}\n\n"
        "<i>Bu matn userga to'lov paytida ko'rsatiladi.</i>"
    )
    await show(callback, bot, text, kb.edit_kb("card_set"))


@router.callback_query(section("card_set"))
async def ask_card(callback: CallbackQuery, bot: Bot, state: FSMContext) -> None:
    await state.set_state(AdminStates.card)
    await callback.answer()
    await show(
        callback,
        bot,
        "💳 Karta ma'lumotlarini yuboring, masalan:\n\n"
        "<code>💳 8600 1234 5678 9012\n👤 Bekhruz Familiya</code>",
        kb.cancel_kb(),
    )


@router.message(AdminStates.card, F.text)
async def save_card(message: Message, repo: Repo, state: FSMContext) -> None:
    await state.clear()
    await repo.settings.set(SettingKey.CARD_INFO, message.html_text)
    await message.answer("✅ Karta ma'lumotlari saqlandi.", reply_markup=kb.back_kb())


# ───────────────────────────── Sites ─────────────────────────────

SITE_KEYS = {
    "1": (SettingKey.SITE1_TITLE, SettingKey.SITE1_URL),
    "2": (SettingKey.SITE2_TITLE, SettingKey.SITE2_URL),
}


async def sites_text(repo: Repo) -> str:
    lines = ["🌐 <b>Saytlar</b> (asosiy menyudagi tugmalar)\n"]
    for no, (title_key, url_key) in SITE_KEYS.items():
        title = await repo.settings.get(title_key)
        url = await repo.settings.get(url_key)
        lines.append(
            f"{no}. {html.escape(title or '')} — {url or "❌ URL yo'q (tugma ko'rinmaydi)"}"
        )
    return "\n".join(lines)


@router.callback_query(section("sites"))
async def sites(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    await show(callback, bot, await sites_text(repo), kb.sites_kb())


@router.callback_query(section("site"))
async def ask_site(
    callback: CallbackQuery, callback_data: AdminCb, bot: Bot, state: FSMContext
) -> None:
    await state.set_state(AdminStates.site)
    await state.update_data(site_no=callback_data.arg)
    await callback.answer()
    await show(
        callback,
        bot,
        f"🌐 {callback_data.arg}-sayt.\n\n"
        "Format: <code>Tugma nomi | https://example.com</code>\n"
        "Faqat URL yuborsangiz, nomi o'zgarmaydi.\n"
        "Tugmani yashirish uchun <code>-</code> yuboring.",
        kb.cancel_kb(),
    )


@router.message(AdminStates.site, F.text)
async def save_site(message: Message, repo: Repo, state: FSMContext) -> None:
    site_no = (await state.get_data())["site_no"]
    title_key, url_key = SITE_KEYS[site_no]
    raw = (message.text or "").strip()
    if raw == "-":
        await repo.settings.delete(url_key)
    else:
        title, _, url = raw.rpartition("|")
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            await message.answer("❗️ URL http:// yoki https:// bilan boshlanishi kerak.")
            return
        if title.strip():
            await repo.settings.set(title_key, title.strip())
        await repo.settings.set(url_key, url)
    await state.clear()
    await message.answer(await sites_text(repo), reply_markup=kb.sites_kb())


# ───────────────────────────── Referral goal ─────────────────────────────


@router.callback_query(section("refgoal"))
async def ref_goal(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    goal = await repo.settings.get_int(SettingKey.REFERRAL_GOAL, 10)
    text = (
        "👥 <b>Referral maqsadi</b>\n\n"
        f"Kitobni bepul olish uchun <b>{goal}</b> ta do'st taklif qilish kerak."
    )
    await show(callback, bot, text, kb.edit_kb("refgoal_set"))


@router.callback_query(section("refgoal_set"))
async def ask_ref_goal(callback: CallbackQuery, bot: Bot, state: FSMContext) -> None:
    await state.set_state(AdminStates.ref_goal)
    await callback.answer()
    await show(callback, bot, "👥 Nechta do'st kerak? Son yuboring (1–1000).", kb.cancel_kb())


@router.message(AdminStates.ref_goal, F.text)
async def save_ref_goal(message: Message, repo: Repo, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= 1000:
        await message.answer("❗️ 1 dan 1000 gacha son yuboring.")
        return
    await state.clear()
    await repo.settings.set(SettingKey.REFERRAL_GOAL, int(raw))
    await message.answer(f"✅ Saqlandi: {raw} ta do'st.", reply_markup=kb.back_kb())


# ───────────────────────────── Wrong input in a state ─────────────────────────────


@router.message(AdminStates.product_desc)
@router.message(AdminStates.product_price)
@router.message(AdminStates.card)
@router.message(AdminStates.site)
@router.message(AdminStates.ref_goal)
async def expect_text(message: Message) -> None:
    await message.answer("❗️ Matn yuboring.", reply_markup=kb.cancel_kb())


@router.message(AdminStates.product_cover)
async def expect_photo(message: Message) -> None:
    await message.answer("❗️ Rasm yuboring.", reply_markup=kb.cancel_kb())
