"""Store/send admin-provided content (trial lesson, book files) as a list of Telegram file_ids."""

from typing import TypedDict

from aiogram import Bot
from aiogram.types import Message


class MediaItem(TypedDict):
    type: str  # video | document | photo | audio | text
    file_id: str | None
    caption: str | None


def item_from_message(message: Message) -> MediaItem | None:
    caption = message.html_text if (message.caption or message.text) else None
    if message.video:
        return {"type": "video", "file_id": message.video.file_id, "caption": caption}
    if message.document:
        return {"type": "document", "file_id": message.document.file_id, "caption": caption}
    if message.photo:
        return {"type": "photo", "file_id": message.photo[-1].file_id, "caption": caption}
    if message.audio:
        return {"type": "audio", "file_id": message.audio.file_id, "caption": caption}
    if message.text:
        return {"type": "text", "file_id": None, "caption": caption}
    return None


async def send_items(bot: Bot, chat_id: int, items: list[MediaItem]) -> None:
    for item in items:
        file_id, caption = item["file_id"], item["caption"]
        match item["type"]:
            case "video":
                await bot.send_video(chat_id, file_id, caption=caption)
            case "document":
                await bot.send_document(chat_id, file_id, caption=caption)
            case "photo":
                await bot.send_photo(chat_id, file_id, caption=caption)
            case "audio":
                await bot.send_audio(chat_id, file_id, caption=caption)
            case "text" if caption:
                await bot.send_message(chat_id, caption)
