import html
import logging
from datetime import datetime, timedelta, timezone

from telegram.error import TelegramError

log = logging.getLogger("bot")
IST = timezone(timedelta(hours=5, minutes=30))
esc = html.escape


def ist(dt: datetime | None) -> str:
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST") if dt else "-"


def msg_link(chat_id: int, message_id: int) -> str:
    """Link to a message in a private supergroup (-100xxxxxxxxxx)."""
    return f"https://t.me/c/{str(chat_id).removeprefix('-100')}/{message_id}"


def mention(user_id: int, name: str) -> str:
    return f'<a href="tg://user?id={user_id}">{esc(name)}</a>'


async def safe(coro):
    """Run a non-critical Telegram call; log instead of crashing."""
    try:
        return await coro
    except TelegramError as e:
        log.warning("Telegram call failed: %s", e)
        return None


async def is_staff(context, user_id: int) -> bool:
    """Owner or appointed support admin."""
    return (user_id in context.bot_data["cfg"].owner_ids
            or await context.bot_data["db"].is_support_admin(user_id))


def parse_ticket_id(raw: str) -> int | str | None:
    """Accept T-6F9D54, #T-6F9D54, 6F9D54, or a legacy numeric ticket id."""
    raw = raw.strip().upper().lstrip("#")
    prefixed = raw.startswith("T-")
    if prefixed:
        raw = raw[2:]
    if len(raw) == 6 and all(c in "0123456789ABCDEF" for c in raw) and (prefixed or not raw.isdigit()):
        return "T-" + raw
    return int(raw) if raw.isdigit() else None
