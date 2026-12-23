"""Ticket creation, accept/reject, two-way relay and closing."""
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from .. import keyboards as kb
from ..db import now
from ..i18n import t
from ..utils import esc, is_staff, ist, mention, msg_link, parse_ticket_id, safe

MAX_ISSUE = 3000
TYPE_NAMES = {"mute": "Mute / Ban", "fraud": "Fraud / Scam", "other": "Other"}


def card_text(tk: dict) -> str:
    username = f"\nUsername: @{tk['username']}" if tk.get("username") else ""
    return (f"🎫 <b>Ticket #{tk['_id']}</b>\n"
            f"Issue: {TYPE_NAMES[tk['type']]}\n"
            f"Time: {ist(tk['created_at'])}\n"
            f"Name: {mention(tk['user_id'], tk['name'])}\n"
            f"User ID: <code>{tk['user_id']}</code>{username}\n\n"
            f"<b>Explanation:</b>\n{esc(tk['text'])}")


async def private_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Every non-command message sent to the bot in private."""
    msg, user = update.message, update.effective_user
    db = context.bot_data["db"]
    data = await db.user(user.id)

    # Owner typing the ID of a new support admin
    if data.get("state") == "add_admin" and user.id in context.bot_data["cfg"].owner_ids:
        from .owner import receive_admin_id
        return await receive_admin_id(update, context)

    lang = data.get("lang", "en")
    if data.get("state") == "issue":
        return await create_ticket(update, context, data["issue_type"], lang)

    tk = await db.active_ticket(user.id)
    if not tk:
        return await msg.reply_text(t(lang, "use_menu"))
    if tk["status"] == "pending":
        return await msg.reply_text(t(lang, "waiting", id=tk["_id"]))
    await relay_to_admins(update, context, tk, lang)


async def create_ticket(update, context, issue_type: str, lang: str):
    msg, user = update.message, update.effective_user
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    text = msg.text or msg.caption or ("(attachment)" if msg.effective_attachment else None)
    if not text:
        return await msg.reply_text(t(lang, "use_menu"))
    if len(text) > MAX_ISSUE:
        return await msg.reply_text(t(lang, "too_long"))

    tk = await db.create_ticket(user, issue_type, text)
    await db.set_user(user.id, state=None)
    if tk is None:
        active = await db.active_ticket(user.id)
        return await msg.reply_html(t(lang, "has_active", id=active["_id"]))

    card = await safe(context.bot.send_message(
        cfg.admin_group, card_text(tk), parse_mode=ParseMode.HTML,
        reply_markup=kb.accept_reject(tk["_id"])))
    if not card:
        await db.delete_ticket(tk["_id"])
        return await msg.reply_text(t(lang, "failed"))

    await db.update_ticket(tk["_id"], card_id=card.message_id)
    await db.map_message(card.message_id, tk["_id"])
    await safe(card.pin(disable_notification=False))
    if msg.effective_attachment:
        copy = await safe(msg.copy(cfg.admin_group, reply_to_message_id=card.message_id))
        if copy:
            await db.map_message(copy.message_id, tk["_id"])
    await msg.reply_html(t(lang, "created", id=tk["_id"]))


async def relay_to_admins(update, context, tk: dict, lang: str):
    msg = update.message
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    header = f"👤 <b>#{tk['_id']}</b> {esc(tk['name'])}"
    body = f"{header}\n{esc(msg.text)}" if msg.text and len(msg.text) <= 3900 else header
    head = await safe(context.bot.send_message(
        cfg.admin_group, body, parse_mode=ParseMode.HTML,
        reply_to_message_id=tk.get("card_id"), allow_sending_without_reply=True))
    if not head:
        return await msg.reply_text(t(lang, "not_sent"))
    await db.map_message(head.message_id, tk["_id"])
    if body == header:  # media or very long text
        copy = await safe(msg.copy(cfg.admin_group, reply_to_message_id=head.message_id))
        if not copy:
            return await msg.reply_text(t(lang, "not_sent"))
        await db.map_message(copy.message_id, tk["_id"])
    await db.add_history(tk["_id"], "user", msg.text or msg.caption or "(attachment)")


async def decide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Accept / Reject buttons on the ticket card."""
    query = update.callback_query
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    admin = query.from_user
    if query.message.chat.id != cfg.admin_group or not await is_staff(context, admin.id):
        return await query.answer("You are not a support admin.", show_alert=True)

    _, action, raw = query.data.split(":")
    ticket_id = int(raw)
    if action == "accept":
        fields = {"status": "open", "accepted_at": now()}
    else:
        fields = {"status": "rejected", "active": False, "closed_at": now()}
    tk = await db.transition(ticket_id, "pending", admin_id=admin.id, admin_name=admin.full_name, **fields)
    if not tk:
        return await query.answer("Already handled.", show_alert=True)
    await query.answer()

    verb = "✅ Accepted" if action == "accept" else "❌ Rejected"
    await safe(query.edit_message_text(
        card_text(tk) + f"\n\n{verb} by {mention(admin.id, admin.full_name)}", parse_mode=ParseMode.HTML))
    lang = await db.lang(tk["user_id"])
    if action == "accept":
        await safe(context.bot.send_message(
            tk["user_id"], t(lang, "accepted", id=ticket_id), parse_mode=ParseMode.HTML))
    else:
        await safe(query.message.unpin())
        await safe(context.bot.send_message(
            tk["user_id"], t(lang, "rejected", id=ticket_id), parse_mode=ParseMode.HTML,
            reply_markup=kb.after_close(lang)))


def can_handle(context, tk: dict, user_id: int) -> bool:
    return user_id == tk.get("admin_id") or user_id in context.bot_data["cfg"].owner_ids


async def admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """A reply in the admin group to a ticket message is forwarded to the user."""
    msg, admin = update.message, update.effective_user
    db = context.bot_data["db"]
    ticket_id = await db.ticket_for_message(msg.reply_to_message.message_id)
    if ticket_id is None:
        return
    tk = await db.ticket(ticket_id)
    if not tk or tk["status"] != "open":
        return await msg.reply_text("This ticket is not open. Accept it first, or it is already closed.")
    if not await is_staff(context, admin.id) or not can_handle(context, tk, admin.id):
        return await msg.reply_text("Only the admin handling this ticket (or an owner) can reply.")

    lang = await db.lang(tk["user_id"])
    header = t(lang, "from_support", id=ticket_id)
    if msg.text:
        sent = await safe(context.bot.send_message(
            tk["user_id"], f"{header}\n{esc(msg.text)}"[:4096], parse_mode=ParseMode.HTML))
    else:
        await safe(context.bot.send_message(tk["user_id"], header, parse_mode=ParseMode.HTML))
        sent = await safe(msg.copy(tk["user_id"]))
    if not sent:
        return await msg.reply_text("⚠️ Not delivered (the user may have blocked the bot).")
    await db.map_message(msg.message_id, ticket_id)
    await db.add_history(ticket_id, "admin", msg.text or msg.caption or "(attachment)")


async def solved(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/solved <id>, or /solved as a reply to any message of that ticket."""
    msg, admin = update.message, update.effective_user
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    ticket_id = parse_ticket_id(context.args[0]) if context.args else None
    if ticket_id is None and msg.reply_to_message:
        ticket_id = await db.ticket_for_message(msg.reply_to_message.message_id)
    if ticket_id is None:
        return await msg.reply_text("Use /solved <ticket id>, or reply to the ticket message with /solved")

    tk = await db.ticket(ticket_id)
    if not tk or tk["status"] != "open":
        return await msg.reply_text(f"#{ticket_id} is not an open ticket.")
    if not await is_staff(context, admin.id) or not can_handle(context, tk, admin.id):
        return await msg.reply_text("Only the admin handling this ticket (or an owner) can close it.")
    if not await db.transition(ticket_id, "open", status="solved", active=False, closed_at=now()):
        return

    if tk.get("card_id"):
        await safe(context.bot.unpin_chat_message(cfg.admin_group, message_id=tk["card_id"]))
    lang = await db.lang(tk["user_id"])
    await safe(context.bot.send_message(
        tk["user_id"], t(lang, "closed", id=ticket_id), parse_mode=ParseMode.HTML,
        reply_markup=kb.after_close(lang)))
    await msg.reply_text(f"✅ Ticket #{ticket_id} closed.")


async def pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    tickets = await db.pending_tickets()
    if not tickets:
        return await update.message.reply_text("No pending tickets 🎉")
    rows = []
    for tk in tickets:
        link = (f'<a href="{msg_link(cfg.admin_group, tk["card_id"])}">Open</a>'
                if tk.get("card_id") else "-")
        when = ist(tk["created_at"]).replace(" IST", "")
        rows.append(f"<code>#{tk['_id']}</code> | {when} | {link}")
    for i in range(0, len(rows), 40):
        await update.message.reply_html(
            f"<b>Pending tickets: {len(rows)}</b>\n<b>Ticket | Raised (IST) | Message</b>\n"
            + "\n".join(rows[i:i + 40]))
