"""Reusable screens shown to users."""

from aiogram import Bot
from aiogram.types import ReplyKeyboardMarkup

from app import texts
from app.db.repositories import Repo, SettingKey
from app.keyboards import callbacks as cb
from app.keyboards import user as kb
from app.texts import fmt_price

CAPTION_LIMIT = 1000  # Telegram caption limit is 1024; keep some margin for HTML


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


async def reply_keyboard_for(repo: Repo, user_id: int) -> ReplyKeyboardMarkup:
    return kb.reply_kb(has_marathon=await repo.purchases.has(user_id, "listening"))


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
    if product.cover_file_id:
        if len(text) <= CAPTION_LIMIT:
            await bot.send_photo(chat_id, product.cover_file_id, caption=text, reply_markup=markup)
            return
        await bot.send_photo(chat_id, product.cover_file_id)
    await bot.send_message(chat_id, text, reply_markup=markup)
