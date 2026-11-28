from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Config
from app.db.repositories import Repo, SettingKey
from app.handlers.user.start import safe_delete
from app.keyboards import callbacks as cb
from app.keyboards.user import referral_kb
from app.services.referral import check_and_reward, referral_link

router = Router(name="user.referral")


@router.callback_query(F.data == cb.REF_INFO)
async def referral_info(callback: CallbackQuery, bot: Bot, repo: Repo) -> None:
    user_id = callback.from_user.id
    await callback.answer()
    if isinstance(callback.message, Message):
        await safe_delete(callback.message)
    link = await referral_link(bot, user_id)
    goal = await repo.settings.get_int(SettingKey.REFERRAL_GOAL, 10)
    count = await repo.referrals.count(user_id)
    # Not protected: the user must be able to copy and forward their own link.
    await bot.send_message(
        user_id,
        texts.REFERRAL_INFO.format(goal=goal, count=count, link=link),
        reply_markup=referral_kb(link),
        protect_content=False,
        disable_web_page_preview=True,
    )


@router.callback_query(F.data == cb.REF_CHECK)
async def referral_check(callback: CallbackQuery, bot: Bot, repo: Repo, config: Config) -> None:
    user_id = callback.from_user.id
    if await repo.purchases.has(user_id, "book"):
        await callback.answer(texts.REF_ALREADY, show_alert=True)
        return
    result = await check_and_reward(bot, repo, config, user_id)
    if result.rewarded:
        await callback.answer()
        return
    text = texts.REF_PROGRESS.format(
        valid=result.valid, goal=result.goal, left=result.goal - result.valid
    )
    gone = result.total - result.valid
    if gone > 0:
        text += texts.REF_GONE_NOTE.format(gone=gone)
    await callback.answer(text, show_alert=True)
