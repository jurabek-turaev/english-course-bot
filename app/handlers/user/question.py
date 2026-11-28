import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Config
from app.db.repositories import Repo
from app.keyboards import callbacks as cb
from app.keyboards.user import cancel_kb
from app.services.admin_cards import send_question_card
from app.states import QuestionStates

log = logging.getLogger(__name__)
router = Router(name="user.question")

QUESTION_CONTENT = F.text | F.photo | F.voice | F.video | F.video_note | F.document | F.audio


@router.message(F.text == texts.BTN_ASK)
async def ask_teacher(message: Message, repo: Repo, state: FSMContext) -> None:
    if not await repo.purchases.has(message.chat.id, "listening"):
        await message.answer(texts.ASK_ONLY_MARATHON)
        return
    await state.set_state(QuestionStates.waiting)
    await message.answer(texts.ASK_PROMPT, reply_markup=cancel_kb(cb.ASK_CANCEL))


@router.callback_query(F.data == cb.ASK_CANCEL)
async def cancel_question(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(texts.CANCELLED)


@router.message(QuestionStates.waiting, QUESTION_CONTENT)
async def receive_question(
    message: Message, bot: Bot, repo: Repo, config: Config, state: FSMContext
) -> None:
    await state.clear()
    question_id = await repo.questions.create(message.chat.id)
    try:
        admin_message_id = await send_question_card(bot, config.admin_id, question_id, message)
    except TelegramAPIError as e:
        log.error("Cannot deliver question #%s to admin: %s", question_id, e)
        await message.answer(texts.ASK_FAILED)
        return
    await repo.questions.set_admin_message(question_id, admin_message_id)
    await message.answer(texts.ASK_SENT)


@router.message(QuestionStates.waiting)
async def unsupported_question(message: Message) -> None:
    await message.answer(texts.ASK_UNSUPPORTED, reply_markup=cancel_kb(cb.ASK_CANCEL))
