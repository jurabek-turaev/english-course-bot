"""Cards sent to the admin chat (payments, questions). Not protected so admin can forward."""

import html

from aiogram import Bot
from aiogram.types import Message, ReplyParameters

from app.db.repositories import Payment, Repo
from app.keyboards.admin import PRODUCT_LABELS, answer_kb, payment_review_kb
from app.texts import fmt_price, fmt_time


def user_line(full_name: str, username: str | None, user_id: int) -> str:
    uname = f" (@{username})" if username else ""
    return f"👤 {html.escape(full_name)}{uname}\n🆔 <code>{user_id}</code>"


async def send_payment_card(bot: Bot, admin_id: int, repo: Repo, payment: Payment) -> None:
    user = await repo.users.get(payment.user_id)
    name = user["full_name"] if user else "—"
    username = user["username"] if user else None
    caption = (
        f"🧾 <b>Yangi to'lov #{payment.id}</b>\n\n"
        f"{user_line(name, username, payment.user_id)}\n"
        f"📦 {PRODUCT_LABELS.get(payment.product_code, payment.product_code)}\n"
        f"💰 {fmt_price(payment.amount)} so'm\n"
        f"🕒 {fmt_time(payment.created_at)}"
    )
    markup = payment_review_kb(payment.id)
    if payment.receipt_type == "photo":
        await bot.send_photo(
            admin_id,
            payment.receipt_file_id,
            caption=caption,
            reply_markup=markup,
            protect_content=False,
        )
    else:
        await bot.send_document(
            admin_id,
            payment.receipt_file_id,
            caption=caption,
            reply_markup=markup,
            protect_content=False,
        )


async def send_question_card(bot: Bot, admin_id: int, question_id: int, message: Message) -> int:
    """Sends the user's question to admin. Returns the admin-side message id."""
    user = message.from_user
    assert user is not None
    header = (
        f"❓ <b>Ustozga savol #{question_id}</b>\n"
        f"{user_line(user.full_name, user.username, user.id)}\n"
        "━━━━━━━━━━━━"
    )
    markup = answer_kb(question_id)
    if message.text:
        body = html.escape(message.text)[:3500]
        sent = await bot.send_message(
            admin_id, f"{header}\n{body}", reply_markup=markup, protect_content=False
        )
        return sent.message_id
    if message.video_note:
        # Round videos can't carry a caption: send the card, then the video as a reply to it.
        card = await bot.send_message(
            admin_id, f"{header}\n🎥 Video xabar 👇", reply_markup=markup, protect_content=False
        )
        await bot.copy_message(
            admin_id,
            message.chat.id,
            message.message_id,
            reply_parameters=ReplyParameters(message_id=card.message_id),
            protect_content=False,
        )
        return card.message_id
    body = html.escape(message.caption or "")[:800]
    copied = await bot.copy_message(
        admin_id,
        message.chat.id,
        message.message_id,
        caption=f"{header}\n{body}",
        reply_markup=markup,
        protect_content=False,
    )
    return copied.message_id
