from aiogram import F, Router
from aiogram.enums import ChatType

from app.filters.admin import IsAdmin
from app.handlers.admin import panel, payments, questions, settings

router = Router(name="admin")
router.message.filter(F.chat.type == ChatType.PRIVATE, IsAdmin())
router.callback_query.filter(IsAdmin())

# panel first: /start, /admin and the reply-button guard must beat state handlers.
router.include_routers(panel.router, payments.router, questions.router, settings.router)
