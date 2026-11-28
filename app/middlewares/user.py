from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

from app.db.repositories import Repo


class UserMiddleware(BaseMiddleware):
    """Registers users in the DB and exposes `is_new_user` to handlers.

    Each user is upserted once per process run to avoid a DB write on every update.
    """

    def __init__(self) -> None:
        self._seen: set[int] = set()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        is_new = False
        if user is not None and not user.is_bot and user.id not in self._seen:
            repo: Repo = data["repo"]
            is_new = await repo.users.upsert(user.id, user.username, user.full_name)
            self._seen.add(user.id)
        data["is_new_user"] = is_new
        return await handler(event, data)
