import html

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import texts
from app.db.repositories import Repo
from app.keyboards import callbacks as cb
from app.services.referral import parse_ref_payload, register_referral
from app.services.subscription import is_subscribed
from app.ui import reply_keyboard_for, send_main_menu, send_subscribe_prompt

router = Router(name="user.start")


async def safe_delete(message: Message | None) -> None:
    if message is None:
        return
    try:
        await message.delete()
    except TelegramBadRequest:
        pass  # too old or already deleted


async def on_subscribed(bot: Bot, repo: Repo, user_id: int, full_name: str) -> None:
    await register_referral(bot, repo, user_id)
    await bot.send_message(
        user_id,
        texts.WELCOME.format(name=html.escape(full_name)),
        reply_markup=await reply_keyboard_for(repo, user_id),
    )
    await send_main_menu(bot, repo, user_id)


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    command: CommandObject,
    bot: Bot,
    repo: Repo,
    state: FSMContext,
    is_new_user: bool,
) -> None:
    await state.clear()
    user = message.from_user
    assert user is not None

    referrer_id = parse_ref_payload(command.args)
    if (
        is_new_user
        and referrer_id is not None
        and referrer_id != user.id
        and await repo.users.exists(referrer_id)
    ):
        await repo.users.set_referrer(user.id, referrer_id)

    if not await is_subscribed(bot, repo, user.id):
        await send_subscribe_prompt(bot, repo, user.id)
        return
    await on_subscribed(bot, repo, user.id, user.full_name)


@router.callback_query(F.data == cb.SUB_CHECK)
async def check_subscription(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    user = callback.from_user
    if not await is_subscribed(bot, repo, user.id, use_cache=False):
        await callback.answer(texts.NOT_SUBSCRIBED_ALERT, show_alert=True)
        return
    await callback.answer()
    if isinstance(callback.message, Message):
        await safe_delete(callback.message)
    await on_subscribed(bot, repo, user.id, user.full_name)


@router.message(F.text == texts.BTN_MENU)
async def menu_button(message: Message, bot: Bot, repo: Repo, state: FSMContext) -> None:
    await state.clear()
    await send_main_menu(bot, repo, message.chat.id)


@router.callback_query(F.data == cb.MENU)
async def menu_callback(callback: CallbackQuery, bot: Bot, repo: Repo, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if isinstance(callback.message, Message):
        await safe_delete(callback.message)
    await send_main_menu(bot, repo, callback.from_user.id)
