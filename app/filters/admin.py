from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject, User

from app.config import Config


class IsAdmin(BaseFilter):
    async def __call__(
        self, event: TelegramObject, config: Config, event_from_user: User | None = None
    ) -> bool:
        return event_from_user is not None and event_from_user.id == config.admin_id
