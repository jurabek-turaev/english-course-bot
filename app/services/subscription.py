import logging
from time import monotonic

from aiogram import Bot
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError

from app.db.repositories import Repo, SettingKey

log = logging.getLogger(__name__)

_CACHE_TTL = 300  # seconds; only positive results are cached
_cache: dict[int, float] = {}


def clear_cache() -> None:
    _cache.clear()


async def is_member(bot: Bot, chat_id: int, user_id: int) -> bool:
    """True if user is in the chat. Fails open on API errors (misconfigured channel etc.)."""
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except TelegramAPIError as e:
        log.warning("get_chat_member(%s, %s) failed: %s", chat_id, user_id, e)
        return True
    if member.status in (
        ChatMemberStatus.CREATOR,
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.MEMBER,
    ):
        return True
    if member.status == ChatMemberStatus.RESTRICTED:
        return bool(getattr(member, "is_member", False))
    return False


async def is_subscribed(bot: Bot, repo: Repo, user_id: int, *, use_cache: bool = True) -> bool:
    if use_cache and _cache.get(user_id, 0) > monotonic():
        return True
    channel_id = await repo.settings.get_int(SettingKey.REQUIRED_CHANNEL_ID)
    if channel_id is None:
        return True
    ok = await is_member(bot, channel_id, user_id)
    if ok:
        _cache[user_id] = monotonic() + _CACHE_TTL
    else:
        _cache.pop(user_id, None)
    return ok
