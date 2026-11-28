from aiogram import Router

from app.handlers import admin, user


def setup_routers() -> Router:
    root = Router(name="root")
    # Admin first; anything the admin sends that admin handlers don't take falls through to
    # the user router, so the admin can also use the bot like a normal user.
    root.include_routers(admin.router, user.router)
    return root
