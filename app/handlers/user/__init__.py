from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.types import Message

from app import texts
from app.config import Config
from app.handlers.user import payment, products, question, referral, start
from app.keyboards.user import reply_kb
from app.middlewares.subscription import SubscriptionMiddleware

router = Router(name="user")
router.message.filter(F.chat.type == ChatType.PRIVATE)

# Inner middlewares propagate to nested routers.
router.message.middleware(SubscriptionMiddleware())
router.callback_query.middleware(SubscriptionMiddleware())

# A router's own handlers run BEFORE its nested routers, so the catch-all fallback must live
# in its own router included last — never directly on `router`.
fallback_router = Router(name="user.fallback")


@fallback_router.message()
async def fallback(message: Message, config: Config) -> None:
    # Also refreshes the keyboard of older users; the admin keeps the admin keyboard.
    markup = None if message.chat.id == config.admin_id else reply_kb()
    await message.answer(texts.UNKNOWN, reply_markup=markup)


# Order matters: start (menu button) must win over state catch-alls.
router.include_routers(
    start.router,
    question.router,
    payment.router,
    products.router,
    referral.router,
    fallback_router,
)
