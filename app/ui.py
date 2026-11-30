"""Reusable screens shown to users."""

import logging
import re

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    InlineKeyboardMarkup,
    InputMediaPhoto,
    InputRichMessage,
    InputRichMessageMedia,
)

from app import texts
from app.db.repositories import Repo, SettingKey
from app.keyboards import callbacks as cb
from app.keyboards import user as kb
from app.texts import fmt_price

log = logging.getLogger(__name__)


async def get_sites(repo: Repo) -> list[tuple[str, str]]:
    sites = []
    for title_key, url_key in (
        (SettingKey.SITE1_TITLE, SettingKey.SITE1_URL),
        (SettingKey.SITE2_TITLE, SettingKey.SITE2_URL),
    ):
        url = await repo.settings.get(url_key)
        if url:
            sites.append((await repo.settings.get(title_key) or url, url))
    return sites


async def send_subscribe_prompt(bot: Bot, repo: Repo, chat_id: int) -> None:
    url = await repo.settings.get(SettingKey.REQUIRED_CHANNEL_URL)
    await bot.send_message(chat_id, texts.SUBSCRIBE, reply_markup=kb.subscribe_kb(url))


async def send_main_menu(bot: Bot, repo: Repo, chat_id: int) -> None:
    bundle = await repo.products.get("bundle")
    sites = await get_sites(repo)
    await bot.send_message(
        chat_id,
        texts.MAIN_MENU,
        reply_markup=kb.main_menu_kb(bundle.price if bundle else 0, sites),
    )


async def send_product(
    bot: Bot, repo: Repo, chat_id: int, user_id: int, code: str, back_data: str = cb.MENU
) -> None:
    """Product screen. `back_data` lets the admin preview return to the admin panel."""
    products = await repo.products.all()
    product = products[code]
    owned = await repo.purchases.codes(user_id)
    user = await repo.users.get(user_id)
    trial_used = bool(user and user["trial_used"])

    text = product.description
    has_l, has_b = "listening" in owned, "book" in owned
    if code == "bundle":
        if has_l and has_b:
            text += texts.BUNDLE_OWNED_ALL
        elif has_b:
            text += texts.BUNDLE_HAS_BOOK
        elif has_l:
            text += texts.BUNDLE_HAS_LISTENING
        else:
            text += texts.PRICE_LINE.format(price=fmt_price(product.price))
    elif code in owned:
        text += texts.OWNED_LISTENING if code == "listening" else texts.OWNED_BOOK
    else:
        text += texts.PRICE_LINE.format(price=fmt_price(product.price))

    markup = kb.product_kb(code, products, owned, trial_used, back_data)
    await _send_card(bot, chat_id, product.cover_file_ids[:10], text, markup)


async def _send_card(
    bot: Bot, chat_id: int, covers: list[str], text: str, markup: InlineKeyboardMarkup
) -> None:
    """Photos, text and inline buttons in ONE message, whatever the photo count."""
    if not covers:
        await bot.send_message(chat_id, text, reply_markup=markup)
        return
    if len(covers) == 1 and texts.fits_caption(text):
        await bot.send_photo(chat_id, covers[0], caption=text, reply_markup=markup)
        return
    # Albums can't carry inline buttons and captions stop at 1024 chars; rich messages do both.
    try:
        await bot.send_rich_message(chat_id, _rich_card(covers, text), reply_markup=markup)
    except TelegramBadRequest as e:
        log.warning("Rich message failed, falling back to an album: %s", e)
        await _send_card_fallback(bot, chat_id, covers, text, markup)


def _rich_card(covers: list[str], text: str) -> InputRichMessage:
    media = [
        InputRichMessageMedia(id=f"p{i}", media=InputMediaPhoto(media=file_id))
        for i, file_id in enumerate(covers)
    ]
    photos = "".join(f'<img src="tg://photo?id={m.id}"/>' for m in media)
    if len(media) > 1:
        photos = f"<tg-collage>{photos}</tg-collage>"
    # Quotes are separate blocks in rich HTML, so newlines around them would add empty lines.
    body = re.sub(r"\n*(<blockquote[^>]*>.*?</blockquote>)\n*", r"\1", text, flags=re.DOTALL)
    # Newlines need <br>, except inside <pre>, which keeps them as they are.
    parts = re.split(r"(<pre>.*?</pre>)", body, flags=re.DOTALL)
    body = "".join(p if p.startswith("<pre>") else p.replace("\n", "<br>") for p in parts)
    return InputRichMessage(html=f"{photos}<p>{body}</p>", media=media)


async def _send_card_fallback(
    bot: Bot, chat_id: int, covers: list[str], text: str, markup: InlineKeyboardMarkup
) -> None:
    as_caption = texts.fits_caption(text)
    caption = text if as_caption else None
    if len(covers) == 1:
        await bot.send_photo(chat_id, covers[0], caption=caption)
    else:
        await bot.send_media_group(
            chat_id,
            [
                InputMediaPhoto(media=file_id, caption=caption if i == 0 else None)
                for i, file_id in enumerate(covers)
            ],
        )
    await bot.send_message(chat_id, texts.CARD_ACTIONS if as_caption else text, reply_markup=markup)
