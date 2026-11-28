import html
import logging
from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app import texts
from app.config import Config
from app.db.repositories import Repo, SettingKey
from app.keyboards.user import ref_claim_kb
from app.services import delivery
from app.services.subscription import is_member

log = logging.getLogger(__name__)


async def referral_link(bot: Bot, user_id: int) -> str:
    me = await bot.me()
    return f"https://t.me/{me.username}?start=ref_{user_id}"


def parse_ref_payload(payload: str | None) -> int | None:
    if not payload or not payload.startswith("ref_"):
        return None
    try:
        return int(payload.removeprefix("ref_"))
    except ValueError:
        return None


async def register_referral(bot: Bot, repo: Repo, user_id: int) -> None:
    """Called once the (new) user has passed the subscription check."""
    user = await repo.users.get(user_id)
    if user is None or user["referrer_id"] is None:
        return
    referrer_id = user["referrer_id"]
    if not await repo.referrals.add(user_id, referrer_id):
        return  # already counted

    count = await repo.referrals.count(referrer_id)
    goal = await repo.settings.get_int(SettingKey.REFERRAL_GOAL, 10) or 10
    text = texts.REF_NEW.format(name=html.escape(user["full_name"]), count=count, goal=goal)
    markup = None
    if count >= goal and not await repo.purchases.has(referrer_id, "book"):
        text += texts.REF_GOAL_REACHED
        markup = ref_claim_kb()
    try:
        await bot.send_message(referrer_id, text, reply_markup=markup)
    except TelegramAPIError as e:
        log.info("Cannot notify referrer %s: %s", referrer_id, e)


@dataclass(slots=True)
class ReferralCheck:
    valid: int
    total: int
    goal: int
    rewarded: bool


async def check_and_reward(bot: Bot, repo: Repo, config: Config, user_id: int) -> ReferralCheck:
    """Re-validates that invited friends are still subscribed; grants the book on success."""
    goal = await repo.settings.get_int(SettingKey.REFERRAL_GOAL, 10) or 10
    referred = await repo.referrals.referred_ids(user_id)
    channel_id = await repo.settings.get_int(SettingKey.REQUIRED_CHANNEL_ID)

    valid = 0
    for friend_id in referred:
        if channel_id is None or await is_member(bot, channel_id, friend_id):
            valid += 1
        if valid >= goal:
            break

    rewarded = False
    if valid >= goal and await delivery.grant(repo, user_id, "book", "referral"):
        rewarded = True
        await bot.send_message(user_id, texts.REF_REWARDED.format(goal=goal))
        await delivery.deliver_book(bot, repo, config, user_id)
    return ReferralCheck(valid=valid, total=len(referred), goal=goal, rewarded=rewarded)
