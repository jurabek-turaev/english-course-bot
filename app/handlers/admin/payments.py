import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Config
from app.db.repositories import Repo
from app.keyboards.callbacks import PayReviewCb
from app.services import delivery

log = logging.getLogger(__name__)
router = Router(name="admin.payments")


async def _mark_card(callback: CallbackQuery, status_line: str) -> None:
    message = callback.message
    if not isinstance(message, Message):
        return
    try:
        await message.edit_caption(
            caption=f"{message.html_text}\n\n{status_line}", reply_markup=None
        )
    except TelegramBadRequest as e:
        log.warning("Cannot edit payment card: %s", e)


@router.callback_query(PayReviewCb.filter(F.action == "ok"))
async def approve_payment(
    callback: CallbackQuery, callback_data: PayReviewCb, bot: Bot, repo: Repo, config: Config
) -> None:
    payment = await repo.payments.get(callback_data.payment_id)
    if payment is None or not await repo.payments.review(payment.id, "approved"):
        await callback.answer("Bu chek allaqachon ko'rib chiqilgan.", show_alert=True)
        return
    await callback.answer("✅ Tasdiqlandi")
    await _mark_card(callback, "✅ <b>Tasdiqlandi</b>")

    await delivery.grant(repo, payment.user_id, payment.product_code, "payment")
    try:
        await bot.send_message(payment.user_id, texts.PAYMENT_APPROVED)
        await delivery.deliver(bot, repo, config, payment.user_id, payment.product_code)
    except TelegramAPIError as e:
        log.error("Delivery for payment #%s failed: %s", payment.id, e)
        await delivery.notify_admin(
            bot, config, f"⚠️ To'lov #{payment.id}: userga yetkazib bo'lmadi ({e})."
        )


@router.callback_query(PayReviewCb.filter(F.action == "no"))
async def reject_payment(
    callback: CallbackQuery, callback_data: PayReviewCb, bot: Bot, repo: Repo
) -> None:
    payment = await repo.payments.get(callback_data.payment_id)
    if payment is None or not await repo.payments.review(payment.id, "rejected"):
        await callback.answer("Bu chek allaqachon ko'rib chiqilgan.", show_alert=True)
        return
    await callback.answer("❌ Rad etildi")
    await _mark_card(callback, "❌ <b>Rad etildi</b>")
    try:
        await bot.send_message(payment.user_id, texts.PAYMENT_REJECTED)
    except TelegramAPIError as e:
        log.info("Cannot notify user %s about rejection: %s", payment.user_id, e)
