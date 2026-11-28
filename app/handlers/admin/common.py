from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from app.keyboards.admin import admin_menu_kb

ADMIN_MENU_TEXT = "🛠 <b>Admin panel</b>\n\nBo'limni tanlang 👇"


async def show(
    callback: CallbackQuery, bot: Bot, text: str, markup: InlineKeyboardMarkup | None = None
) -> None:
    """Edit the callback's message in place if possible, otherwise send a new one."""
    message = callback.message
    if isinstance(message, Message) and message.text:
        try:
            await message.edit_text(text, reply_markup=markup, disable_web_page_preview=True)
            return
        except TelegramBadRequest as e:
            if "message is not modified" in str(e):
                return
    await bot.send_message(
        callback.from_user.id, text, reply_markup=markup, disable_web_page_preview=True
    )


async def send_admin_menu(bot: Bot, chat_id: int) -> None:
    await bot.send_message(chat_id, ADMIN_MENU_TEXT, reply_markup=admin_menu_kb())
