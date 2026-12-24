"""Main group: /report, /ban, /unban, /del. Admin group: /stats."""
import time

from telegram import ChatMember, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from .. import emojis as E
from .. import ephemeral
from ..db import now
from ..i18n import t
from ..utils import IST, esc, ist, mention, safe

REPORT_COOLDOWN = 30


async def reply_private(update, context, text: str):
    msg = update.effective_message
    if msg.sender_chat:  # anonymous admin: no user to whisper to
        return await safe(msg.reply_html(E.rich(text)))
    await ephemeral.notice(context, msg.chat.id, msg.from_user.id, E.rich(text))


async def reply_group(update, text: str):
    """Plain in-group reply (no ephemeral) used for /report feedback."""
    return await update.effective_message.reply_html(E.rich(text))


async def has_right(update, context, right: str) -> bool:
    msg = update.effective_message
    if msg.sender_chat and msg.sender_chat.id == msg.chat.id:  # anonymous admin
        return True
    member = await safe(context.bot.get_chat_member(msg.chat.id, msg.from_user.id))
    if not member:
        return False
    return member.status == ChatMember.OWNER or (
        member.status == ChatMember.ADMINISTRATOR and getattr(member, right, False))


def target_of(update, context):
    """(user_id, remaining args) from a reply or a leading numeric ID."""
    msg, args = update.effective_message, context.args or []
    if args and args[0].isdigit():
        return int(args[0]), args[1:]
    reply = msg.reply_to_message
    # In forum topics every message "replies" to the topic-created service message
    if reply and not reply.forum_topic_created and reply.from_user and not reply.sender_chat:
        return reply.from_user.id, args
    return None, args


async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg, db, cfg = update.message, context.bot_data["db"], context.bot_data["cfg"]
    lang = await db.lang(msg.from_user.id)
    by_id = bool(context.args) and context.args[0].isdigit()
    reply = msg.reply_to_message
    if reply and reply.forum_topic_created:
        reply = None
    if not by_id and not reply:
        return await reply_group(update, t(lang, "report_usage"))

    last = context.user_data.get("last_report", 0)
    if time.monotonic() - last < REPORT_COOLDOWN:
        return await reply_group(update, t(lang, "report_wait"))

    if by_id:
        user_id, reason = int(context.args[0]), " ".join(context.args[1:])
        member = await safe(context.bot.get_chat_member(cfg.main_group, user_id))
        target = member.user if member else None
        link = msg.link  # the /report message itself
    else:
        target = reply.sender_chat or reply.from_user
        user_id, reason = target.id, " ".join(context.args or [])
        link = reply.link

    username = f"@{target.username}" if target and target.username else "-"
    sent = await safe(context.bot.send_message(
        cfg.admin_group,
        E.rich(
            f"{E.tg_emoji('🚩', E.ALERT)} <b>New report</b>\n"
            f"Reported ID: <code>{user_id}</code>\n"
            f"Username: {esc(username)}\n"
            f"Reason: {esc(reason[:1500]) or 'Not stated'}\n"
            f"Time: {ist(now())}\n"
            f"Reported by: {mention(msg.from_user.id, msg.from_user.full_name)}\n"
            f"Link: {link or '-'}"),
        parse_mode=ParseMode.HTML))
    if sent:
        context.user_data["last_report"] = time.monotonic()
        await reply_group(update, t(lang, "report_sent"))


async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not await has_right(update, context, "can_restrict_members"):
        return
    user_id, rest = target_of(update, context)
    if not user_id:
        return await reply_private(update, context, f"{E.tg_emoji('🔨', E.BAN_MUTE)} Reply to a user with <code>/ban</code>, or send <code>/ban &lt;user id&gt;</code>")
    if await safe(context.bot.ban_chat_member(msg.chat.id, user_id)) is None:
        return await reply_private(update, context, f"{E.tg_emoji('❌', E.CROSS)} Ban failed (is the target an admin?)")
    reason = f"\nReason: {esc(' '.join(rest))}" if rest else ""
    await msg.reply_html(E.rich(f"🔨 Banned <code>{user_id}</code>.{reason}"))


async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not await has_right(update, context, "can_restrict_members"):
        return
    user_id, _ = target_of(update, context)
    if not user_id:
        return await reply_private(update, context, f"{E.tg_emoji('✅', E.CHECK)} Send <code>/unban &lt;user id&gt;</code>")
    if await safe(context.bot.unban_chat_member(msg.chat.id, user_id, only_if_banned=True)) is None:
        return await reply_private(update, context, f"{E.tg_emoji('❌', E.CROSS)} Unban failed.")
    await msg.reply_html(E.rich(f"✅ Unbanned <code>{user_id}</code>."))


async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not await has_right(update, context, "can_delete_messages"):
        return
    if not msg.reply_to_message or msg.reply_to_message.forum_topic_created:
        return await reply_private(update, context, f"{E.tg_emoji('⚠️', E.WARNING)} Reply to a message with <code>/del</code>")
    await safe(msg.reply_to_message.delete())
    await safe(msg.delete())


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db = context.bot_data["db"]
    midnight = now().astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    today = await db.count_tickets({"created_at": {"$gte": midnight}})
    total = await db.count_tickets()
    by = {s: await db.count_tickets({"status": s})
          for s in ("pending", "open", "solved", "rejected", "expired")}
    await update.message.reply_html(
        E.rich(
            f"{E.tg_emoji('📊', E.STATS)} <b>Ticket stats</b>\n"
            f"Raised today (IST): <b>{today}</b>\nRaised till now: <b>{total}</b>\n\n"
            f"Pending: {by['pending']} · Open: {by['open']} · Solved: {by['solved']} · "
            f"Rejected: {by['rejected']} · Auto closed: {by['expired']}"))
