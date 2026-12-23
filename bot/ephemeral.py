"""Ephemeral group messages (visible to one user).

Uses raw Bot API calls, so it doesn't depend on wrapper support in the library.
The bot must be a group admin to send these at any time.
"""
import asyncio

from telegram.constants import ParseMode

from .utils import log, safe


async def send(bot, chat_id: int, user_id: int, text: str, markup=None) -> int | None:
    params = {
        "chat_id": chat_id, "text": text, "parse_mode": ParseMode.HTML,
        "ephemeral_message_parameters": {"receiver_user_id": user_id},
    }
    if markup:
        params["reply_markup"] = markup
    result = await safe(bot.do_api_request("sendMessage", api_kwargs=params))
    if not result:
        log.warning("Ephemeral message to %s not sent", user_id)
        return None
    return result.get("ephemeral_message_id")


async def delete(bot, chat_id: int, user_id: int, ephemeral_id: int):
    await safe(bot.do_api_request("deleteEphemeralMessage", api_kwargs={
        "chat_id": chat_id, "receiver_user_id": user_id,
        "ephemeral_message_id": ephemeral_id,
    }))


async def notice(context, chat_id: int, user_id: int, text: str, seconds: int = 20):
    """Short private notice that removes itself."""
    eid = await send(context.bot, chat_id, user_id, text)
    if eid:
        async def cleanup():
            await asyncio.sleep(seconds)
            await delete(context.bot, chat_id, user_id, eid)
        context.application.create_task(cleanup())
