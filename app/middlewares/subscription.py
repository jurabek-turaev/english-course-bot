from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, TelegramObject, User

from app import texts
from app.config import Config
from app.db.repositories import Repo
from app.keyboards import callbacks as cb
from app.services.subscription import is_subscribed
from app.ui import send_subscribe_prompt


class SubscriptionMiddleware(BaseMiddleware):
    """Blocks user handlers until the user is subscribed to the required channel.

    /start and the "check" button do their own check, so they pass through.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        config: Config = data["config"]
        if user is None or user.id == config.admin_id:
            return await handler(event, data)
        if isinstance(event, Message) and (event.text or "").startswith("/start"):
            return await handler(event, data)
        if isinstance(event, CallbackQuery) and event.data == cb.SUB_CHECK:
            return await handler(event, data)

        bot: Bot = data["bot"]
        repo: Repo = data["repo"]
        if await is_subscribed(bot, repo, user.id):
            return await handler(event, data)

        if isinstance(event, CallbackQuery):
            await event.answer(texts.NOT_SUBSCRIBED_ALERT, show_alert=True)
        await send_subscribe_prompt(bot, repo, user.id)
        return None
