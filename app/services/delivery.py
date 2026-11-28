"""Granting access and delivering purchased products."""

import html
import logging
from datetime import timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app import texts
from app.config import Config
from app.db.repositories import PRODUCT_COMPONENTS, Repo, SettingKey
from app.keyboards.user import reply_kb, url_kb
from app.services.media import send_items

log = logging.getLogger(__name__)


async def notify_admin(bot: Bot, config: Config, text: str) -> None:
    try:
        await bot.send_message(config.admin_id, text, protect_content=False)
    except TelegramAPIError as e:
        log.error("Cannot notify admin: %s", e)


async def create_marathon_link(bot: Bot, repo: Repo, user_id: int) -> str:
    channel_id = await repo.settings.get_int(SettingKey.MARATHON_CHANNEL_ID)
    if channel_id is None:
        raise RuntimeError("Marafon kanali sozlanmagan")
    link = await bot.create_chat_invite_link(
        chat_id=channel_id,
        name=f"user {user_id}",
        member_limit=1,
        expire_date=timedelta(days=1),
    )
    return link.invite_link


async def deliver_marathon(bot: Bot, repo: Repo, config: Config, user_id: int) -> bool:
    try:
        link = await create_marathon_link(bot, repo, user_id)
    except (TelegramAPIError, RuntimeError) as e:
        log.error("Marathon link for %s failed: %s", user_id, e)
        await bot.send_message(user_id, texts.MARATHON_LINK_ERROR)
        await notify_admin(
            bot,
            config,
            f"⚠️ User <code>{user_id}</code> uchun marafon linkini yaratib bo'lmadi:\n"
            f"<code>{html.escape(str(e))}</code>\n\n"
            "/admin → 📢 Kanallar bo'limini tekshiring (bot kanalda admin bo'lishi "
            "va «Invite users» huquqiga ega bo'lishi kerak).",
        )
        return False
    await bot.send_message(
        user_id, texts.MARATHON_WELCOME, reply_markup=url_kb(texts.BTN_JOIN_MARATHON, link)
    )
    return True


async def deliver_book(bot: Bot, repo: Repo, config: Config, user_id: int) -> bool:
    items = await repo.settings.get_json(SettingKey.BOOK_ITEMS, default=[])
    if not items:
        await bot.send_message(user_id, texts.BOOK_UNAVAILABLE)
        await notify_admin(
            bot,
            config,
            f"⚠️ User <code>{user_id}</code> kitobni olishi kerak, lekin kitob fayli "
            "yuklanmagan. /admin → 📦 Mahsulotlar → 📘 → 📄 Kitob fayli.",
        )
        return False
    await bot.send_message(user_id, texts.BOOK_SENT)
    await send_items(bot, user_id, items)
    return True


DELIVERERS = {"listening": deliver_marathon, "book": deliver_book}


async def grant(repo: Repo, user_id: int, product_code: str, source: str) -> list[str]:
    """Adds access rights. Returns the components that were newly granted."""
    new = []
    for component in PRODUCT_COMPONENTS[product_code]:
        if await repo.purchases.add(user_id, component, source):
            new.append(component)
    return new


async def deliver(bot: Bot, repo: Repo, config: Config, user_id: int, product_code: str) -> None:
    components = PRODUCT_COMPONENTS[product_code]
    for component in components:
        await DELIVERERS[component](bot, repo, config, user_id)
    if "listening" in components:
        await bot.send_message(
            user_id, texts.ASK_UNLOCKED, reply_markup=reply_kb(has_marathon=True)
        )
