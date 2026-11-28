from aiogram.fsm.state import State, StatesGroup


class PaymentStates(StatesGroup):
    receipt = State()  # data: product_code


class QuestionStates(StatesGroup):
    waiting = State()


class AdminStates(StatesGroup):
    product_desc = State()  # data: code
    product_price = State()  # data: code
    product_cover = State()  # data: code
    channel = State()  # data: kind (required | marathon)
    card = State()
    site = State()  # data: site_no
    ref_goal = State()
    media = State()  # data: media_key; items are buffered in memory (see admin/settings.py)
    answer = State()  # data: question_id
