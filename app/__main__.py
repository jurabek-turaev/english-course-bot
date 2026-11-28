import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommandScopeChat, BotCommandScopeDefault

from app.config import Config
from app.db.database import Database
from app.db.repositories import Repo
from app.handlers import setup_routers
from app.middlewares.user import UserMiddleware

log = logging.getLogger(__name__)


async def clear_commands(bot: Bot, config: Config) -> None:
    """No command menu: /start leads straight to the goal (subscription for users, panel for
    admin). Also removes command lists set by earlier versions of the bot."""
    await bot.delete_my_commands(scope=BotCommandScopeDefault())
    await bot.delete_my_commands(scope=BotCommandScopeChat(chat_id=config.admin_id))


async def main() -> None:
    config = Config()  # type: ignore[call-arg]  # values come from env / .env
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    db = Database(config.db_path)
    await db.connect()

    # protect_content=True on every message: no forwarding, saving or copying ("copyright").
    bot = Bot(
        token=config.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, protect_content=True),
    )
    dp = Dispatcher(config=config, repo=Repo(db))
    user_mw = UserMiddleware()
    dp.message.outer_middleware(user_mw)
    dp.callback_query.outer_middleware(user_mw)
    dp.include_router(setup_routers())

    try:
        await clear_commands(bot, config)
        await bot.delete_webhook(drop_pending_updates=False)
        log.info("Bot started")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
