from aiogram.filters.callback_data import CallbackData

# Simple, parameter-less callbacks
MENU = "menu"
SUB_CHECK = "sub:check"
TRIAL = "trial"
MARATHON_LINK = "marathon:link"
BOOK_GET = "book:get"
REF_INFO = "ref:info"
REF_CHECK = "ref:check"
PAY_CANCEL = "pay:cancel"
ASK_CANCEL = "ask:cancel"


class ProductCb(CallbackData, prefix="p"):
    code: str


class BuyCb(CallbackData, prefix="buy"):
    code: str


class PayReviewCb(CallbackData, prefix="pr"):
    action: str  # ok | no
    payment_id: int


class AnswerCb(CallbackData, prefix="qa"):
    question_id: int


class AdminCb(CallbackData, prefix="a"):
    section: str
    arg: str = ""
