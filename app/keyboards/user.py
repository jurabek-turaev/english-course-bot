from urllib.parse import quote

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from app import texts
from app.db.repositories import Product
from app.keyboards import callbacks as cb
from app.texts import fmt_price


def reply_kb(*, has_marathon: bool) -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    if has_marathon:
        kb.button(text=texts.BTN_ASK)
    kb.button(text=texts.BTN_MENU)
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True, is_persistent=True)


def subscribe_kb(channel_url: str | None) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if channel_url:
        kb.button(text=texts.BTN_SUBSCRIBE, url=channel_url)
    kb.button(text=texts.BTN_CHECK_SUB, callback_data=cb.SUB_CHECK)
    kb.adjust(1)
    return kb.as_markup()


def main_menu_kb(bundle_price: int, sites: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=texts.BTN_LISTENING, callback_data=cb.ProductCb(code="listening"))
    kb.button(text=texts.BTN_BOOK, callback_data=cb.ProductCb(code="book"))
    kb.button(
        text=texts.BTN_BUNDLE.format(price=fmt_price(bundle_price)),
        callback_data=cb.ProductCb(code="bundle"),
    )
    for title, url in sites:
        kb.button(text=title, url=url)
    kb.adjust(1)
    return kb.as_markup()


def product_kb(
    code: str,
    products: dict[str, Product],
    owned: set[str],
    trial_used: bool,
    back_data: str = cb.MENU,
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()

    def buy(product_code: str, template: str = texts.BTN_BUY) -> None:
        price = fmt_price(products[product_code].price)
        kb.button(text=template.format(price=price), callback_data=cb.BuyCb(code=product_code))

    has_listening = "listening" in owned
    has_book = "book" in owned

    if code == "listening":
        if has_listening:
            kb.button(text=texts.BTN_MARATHON_LINK, callback_data=cb.MARATHON_LINK)
        else:
            if not trial_used:
                kb.button(text=texts.BTN_TRIAL, callback_data=cb.TRIAL)
            buy("listening")
    elif code == "book":
        if has_book:
            kb.button(text=texts.BTN_GET_BOOK, callback_data=cb.BOOK_GET)
        else:
            kb.button(text=texts.BTN_INVITE, callback_data=cb.REF_INFO)
            buy("book")
    elif code == "bundle":
        if has_book and not has_listening:
            buy("listening", texts.BTN_BUY_LISTENING_ONLY)
        elif has_listening and not has_book:
            buy("book", texts.BTN_BUY_BOOK_ONLY)
        elif not has_book and not has_listening:
            buy("bundle")

    kb.button(text=texts.BTN_BACK, callback_data=back_data)
    kb.adjust(1)
    return kb.as_markup()


def buy_kb(code: str, price: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=texts.BTN_BUY.format(price=fmt_price(price)), callback_data=cb.BuyCb(code=code))
    return kb.as_markup()


def cancel_kb(callback_data: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=texts.BTN_CANCEL, callback_data=callback_data)
    return kb.as_markup()


def url_kb(text: str, url: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=text, url=url)
    return kb.as_markup()


def referral_kb(link: str) -> InlineKeyboardMarkup:
    share_url = (
        f"https://t.me/share/url?url={quote(link, safe='')}"
        f"&text={quote(texts.REFERRAL_SHARE_TEXT, safe='')}"
    )
    kb = InlineKeyboardBuilder()
    kb.button(text=texts.BTN_SHARE, url=share_url)
    kb.button(text=texts.BTN_REF_CHECK, callback_data=cb.REF_CHECK)
    kb.button(text=texts.BTN_BACK, callback_data=cb.ProductCb(code="book"))
    kb.adjust(1)
    return kb.as_markup()


def ref_claim_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=texts.BTN_REF_CHECK, callback_data=cb.REF_CHECK)
    return kb.as_markup()
