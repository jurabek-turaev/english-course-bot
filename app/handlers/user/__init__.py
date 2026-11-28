from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.types import Message

from app import texts
from app.handlers.user import payment, products, question, referral, start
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
async def fallback(message: Message) -> None:
    await message.answer(texts.UNKNOWN)


# Order matters: start (menu button) must win over state catch-alls.
router.include_routers(
    start.router,
    question.router,
    payment.router,
    products.router,
    referral.router,
    fallback_router,
)
