import logging

import aiosqlite
from aiogram import Bot, F, Router
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import texts
from app.db.repositories import Repo
from app.keyboards.admin import answer_kb, cancel_kb
from app.keyboards.callbacks import AnswerCb
from app.states import AdminStates

log = logging.getLogger(__name__)
router = Router(name="admin.questions")


async def _deliver_answer(bot: Bot, repo: Repo, message: Message, q: aiosqlite.Row) -> None:
    try:
        await bot.send_message(q["user_id"], texts.ANSWER_HEADER.format(qid=q["id"]))
        await bot.copy_message(q["user_id"], message.chat.id, message.message_id)
    except TelegramForbiddenError:
        await message.answer("❌ User botni bloklagan, javob yetkazilmadi.")
        return
    except TelegramAPIError as e:
        await message.answer(f"❌ Javob yuborilmadi: {e}")
        return

    await repo.questions.mark_answered(q["id"])
    if q["admin_message_id"]:
        try:
            await bot.edit_message_reply_markup(
                chat_id=message.chat.id,
                message_id=q["admin_message_id"],
                reply_markup=answer_kb(q["id"], answered=True),
            )
        except TelegramAPIError:
            pass
    await message.answer(f"✅ Javob yuborildi (savol #{q['id']}).")


@router.callback_query(AnswerCb.filter())
async def start_answer(
    callback: CallbackQuery, callback_data: AnswerCb, bot: Bot, state: FSMContext
) -> None:
    await state.set_state(AdminStates.answer)
    await state.update_data(question_id=callback_data.question_id)
    await callback.answer()
    await bot.send_message(
        callback.from_user.id,
        f"✍️ Savol #{callback_data.question_id} uchun javobingizni yuboring "
        "(matn, rasm, ovozli xabar, video...).",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.answer)
async def answer_from_state(message: Message, bot: Bot, repo: Repo, state: FSMContext) -> None:
    question_id = (await state.get_data()).get("question_id")
    await state.clear()
    q = await repo.questions.get(question_id) if question_id else None
    if q is None:
        await message.answer("Savol topilmadi.")
        return
    await _deliver_answer(bot, repo, message, q)


@router.message(StateFilter(None), F.reply_to_message)
async def answer_by_reply(message: Message, bot: Bot, repo: Repo) -> None:
    """Admin can simply reply (swipe) to a question card."""
    assert message.reply_to_message is not None
    q = await repo.questions.get_by_admin_message(message.reply_to_message.message_id)
    if q is None:
        raise SkipHandler
    await _deliver_answer(bot, repo, message, q)
