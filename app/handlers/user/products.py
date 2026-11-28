import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Config
from app.db.repositories import Repo, SettingKey
from app.handlers.user.start import safe_delete
from app.keyboards import callbacks as cb
from app.keyboards.user import buy_kb, url_kb
from app.services import delivery
from app.services.media import send_items
from app.ui import send_product

log = logging.getLogger(__name__)
router = Router(name="user.products")


@router.callback_query(cb.ProductCb.filter())
async def show_product(
    callback: CallbackQuery, callback_data: cb.ProductCb, bot: Bot, repo: Repo
) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        await safe_delete(callback.message)
    await send_product(bot, repo, callback.from_user.id, callback.from_user.id, callback_data.code)


@router.callback_query(F.data == cb.TRIAL)
async def free_trial(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    user_id = callback.from_user.id
    items = await repo.settings.get_json(SettingKey.TRIAL_ITEMS, default=[])
    if not items:
        await callback.answer(texts.TRIAL_UNAVAILABLE, show_alert=True)
        return
    if not await repo.users.mark_trial_used(user_id):
        await callback.answer(texts.TRIAL_USED, show_alert=True)
        return
    await callback.answer()
    await send_items(bot, user_id, items)
    product = await repo.products.get("listening")
    assert product is not None
    await bot.send_message(
        user_id, texts.TRIAL_AFTER, reply_markup=buy_kb("listening", product.price)
    )


@router.callback_query(F.data == cb.MARATHON_LINK)
async def marathon_link(callback: CallbackQuery, bot: Bot, repo: Repo, config: Config) -> None:
    user_id = callback.from_user.id
    if not await repo.purchases.has(user_id, "listening"):
        await callback.answer(texts.ASK_ONLY_MARATHON, show_alert=True)
        return
    await callback.answer()
    try:
        link = await delivery.create_marathon_link(bot, repo, user_id)
    except (TelegramAPIError, RuntimeError) as e:
        log.error("Marathon link for %s failed: %s", user_id, e)
        await bot.send_message(user_id, texts.MARATHON_LINK_ERROR)
        await delivery.notify_admin(
            bot, config, f"⚠️ User <code>{user_id}</code> marafon linkini ololmadi: {e}"
        )
        return
    await bot.send_message(
        user_id, texts.MARATHON_WELCOME, reply_markup=url_kb(texts.BTN_JOIN_MARATHON, link)
    )


@router.callback_query(F.data == cb.BOOK_GET)
async def book_again(callback: CallbackQuery, bot: Bot, repo: Repo, config: Config) -> None:
    user_id = callback.from_user.id
    if not await repo.purchases.has(user_id, "book"):
        await callback.answer()
        return
    await callback.answer()
    await delivery.deliver_book(bot, repo, config, user_id)
