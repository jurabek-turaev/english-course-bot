import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Config
from app.db.repositories import PRODUCT_COMPONENTS, Repo, SettingKey
from app.keyboards import callbacks as cb
from app.keyboards.user import cancel_kb
from app.services.admin_cards import send_payment_card
from app.states import PaymentStates
from app.texts import fmt_price

log = logging.getLogger(__name__)
router = Router(name="user.payment")


@router.callback_query(cb.BuyCb.filter())
async def start_purchase(
    callback: CallbackQuery, callback_data: cb.BuyCb, bot: Bot, repo: Repo, state: FSMContext
) -> None:
    user_id = callback.from_user.id
    code = callback_data.code

    owned = await repo.purchases.codes(user_id)
    if all(c in owned for c in PRODUCT_COMPONENTS[code]):
        await callback.answer(texts.ALREADY_OWNED, show_alert=True)
        return
    if await repo.payments.has_pending(user_id, code):
        await callback.answer(texts.PAYMENT_PENDING, show_alert=True)
        return
    card = await repo.settings.get(SettingKey.CARD_INFO)
    product = await repo.products.get(code)
    if not card or product is None:
        await callback.answer(texts.PAYMENT_UNAVAILABLE, show_alert=True)
        return

    await callback.answer()
    await state.set_state(PaymentStates.receipt)
    await state.update_data(product_code=code)
    await bot.send_message(
        user_id,
        texts.PAYMENT.format(title=product.title, price=fmt_price(product.price), card=card),
        reply_markup=cancel_kb(cb.PAY_CANCEL),
    )


@router.callback_query(F.data == cb.PAY_CANCEL)
async def cancel_purchase(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(texts.CANCELLED)


@router.message(PaymentStates.receipt, F.photo | F.document)
async def receive_receipt(
    message: Message, bot: Bot, repo: Repo, config: Config, state: FSMContext
) -> None:
    user_id = message.chat.id
    code = (await state.get_data()).get("product_code")
    product = await repo.products.get(code) if code else None
    await state.clear()
    if product is None:
        return
    if await repo.payments.has_pending(user_id, product.code):
        await message.answer(texts.PAYMENT_PENDING)
        return

    if message.photo:
        file_id, file_type = message.photo[-1].file_id, "photo"
    else:
        assert message.document is not None
        file_id, file_type = message.document.file_id, "document"

    payment_id = await repo.payments.create(
        user_id, product.code, product.price, file_id, file_type
    )
    payment = await repo.payments.get(payment_id)
    assert payment is not None
    try:
        await send_payment_card(bot, config.admin_id, repo, payment)
    except TelegramAPIError as e:
        log.error("Cannot send payment #%s to admin: %s", payment_id, e)
    await message.answer(texts.RECEIPT_RECEIVED)


@router.message(PaymentStates.receipt)
async def invalid_receipt(message: Message) -> None:
    await message.answer(texts.RECEIPT_INVALID, reply_markup=cancel_kb(cb.PAY_CANCEL))
