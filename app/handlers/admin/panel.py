from datetime import UTC, datetime

from aiogram import Bot, F, Router
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app import texts
from app.config import Config
from app.db.repositories import Repo
from app.handlers.admin.common import ADMIN_MENU_TEXT, send_admin_menu, show
from app.handlers.admin.settings import media_buffer
from app.keyboards.admin import PRODUCT_LABELS, admin_menu_kb, admin_reply_kb, back_kb
from app.keyboards.callbacks import AdminCb
from app.services.admin_cards import send_payment_card
from app.services.export import users_xlsx
from app.texts import fmt_price

router = Router(name="admin.panel")


@router.message(CommandStart())
@router.message(Command("admin"))
@router.message(F.text == texts.BTN_ADMIN)
async def cmd_admin(message: Message, bot: Bot, state: FSMContext) -> None:
    """/start, /admin or the reply button open the admin panel (and reset any input step)."""
    await state.clear()
    media_buffer.pop(message.chat.id, None)
    if message.text != texts.BTN_ADMIN:
        # Install the persistent reply button; it stays until replaced.
        await message.answer("👋 Xush kelibsiz!", reply_markup=admin_reply_kb())
    await send_admin_menu(bot, message.chat.id)


@router.message(~StateFilter(None), F.text.in_({texts.BTN_MENU, texts.BTN_ASK}))
async def leave_admin_state(message: Message, state: FSMContext) -> None:
    """Reply-keyboard buttons must not be saved as admin input; let user handlers take them."""
    await state.clear()
    media_buffer.pop(message.chat.id, None)
    raise SkipHandler


@router.callback_query(AdminCb.filter(F.section == "menu"))
async def menu(callback: CallbackQuery, bot: Bot) -> None:
    await callback.answer()
    await show(callback, bot, ADMIN_MENU_TEXT, admin_menu_kb())


@router.callback_query(AdminCb.filter(F.section == "cancel"))
async def cancel(callback: CallbackQuery, bot: Bot, state: FSMContext) -> None:
    await state.clear()
    media_buffer.pop(callback.from_user.id, None)
    await callback.answer("Bekor qilindi")
    await show(callback, bot, ADMIN_MENU_TEXT, admin_menu_kb())


@router.callback_query(AdminCb.filter(F.section == "stats"))
async def stats(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer()
    users, today = await repo.users.count(), await repo.users.count_today()
    pay = await repo.payments.stats()
    pending, approved, rejected = (pay.get(s, (0, 0)) for s in ("pending", "approved", "rejected"))
    q_total, q_open = await repo.questions.stats()

    purchase_lines = []
    for row in await repo.purchases.stats():
        source = "to'lov" if row["source"] == "payment" else "referral"
        label = PRODUCT_LABELS.get(row["product_code"], row["product_code"])
        purchase_lines.append(f"  {label} — {source}: <b>{row['cnt']}</b>")

    text = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Userlar: <b>{users}</b> (bugun +{today})\n\n"
        "🛒 Kirish huquqlari:\n" + ("\n".join(purchase_lines) or "  —") + "\n\n"
        "🧾 To'lovlar:\n"
        f"  ⏳ Kutilmoqda: <b>{pending[0]}</b>\n"
        f"  ✅ Tasdiqlangan: <b>{approved[0]}</b> ({fmt_price(approved[1])} so'm)\n"
        f"  ❌ Rad etilgan: <b>{rejected[0]}</b>\n\n"
        f"🤝 Referrallar: <b>{await repo.referrals.total()}</b>\n"
        f"❓ Savollar: <b>{q_total}</b> (javobsiz: {q_open})"
    )
    await show(callback, bot, text, back_kb())


@router.callback_query(AdminCb.filter(F.section == "users"))
async def export_users(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    await callback.answer("Tayyorlanmoqda...")
    rows = await repo.users.export_rows()
    data = users_xlsx(rows, await repo.payments.export_rows())
    now = datetime.now(UTC) + texts.TASHKENT_OFFSET
    filename = f"users_{now:%Y%m%d_%H%M}.xlsx"
    await bot.send_document(
        callback.from_user.id,
        BufferedInputFile(data, filename),
        caption=f"👥 Jami: {len(rows)} ta user",
        protect_content=False,
    )


@router.callback_query(AdminCb.filter(F.section == "pending"))
async def pending_payments(callback: CallbackQuery, bot: Bot, repo: Repo, config: Config) -> None:
    payments = await repo.payments.pending()
    if not payments:
        await callback.answer("Kutilayotgan chek yo'q ✅", show_alert=True)
        return
    await callback.answer()
    for payment in payments:
        await send_payment_card(bot, config.admin_id, repo, payment)
