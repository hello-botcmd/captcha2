"""Ticket creation, accept/reject, two-way relay, closing, feedback and /info."""
from datetime import timedelta

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from .. import emojis as E
from .. import keyboards as kb
from ..db import now
from ..i18n import t
from ..utils import esc, is_staff, ist, mention, msg_link, parse_ticket_id, safe

MAX_ISSUE = 3000
AUTO_CLOSE_MINUTES = 60
TYPE_NAMES = {"mute": "Mute / Ban", "fraud": "Fraud / Scam", "other": "Other"}


def code_of(tk: dict) -> str:
    return tk.get("code") or f"#{tk['_id']}"


def handle_name(admin) -> str:
    return f"@{admin.username}" if admin.username else admin.full_name


def card_text(tk: dict) -> str:
    code = esc(code_of(tk))
    username = f"@{esc(tk['username'])}" if tk.get("username") else "-"
    card = (
        f"{E.tg_emoji('🎫', E.TICKET)} Ticket: <code>{code}</code>\n\n"
        f"{E.tg_emoji('📝', E.MEMO)} Issue: {TYPE_NAMES[tk['type']]}\n\n"
        f"{E.tg_emoji('⏰', E.TIMER)} Time: {ist(tk['created_at'])}\n\n"
        f"{E.tg_emoji('👤', E.USER_NAME)} Name: {mention(tk['user_id'], tk['name'])}\n\n"
        f"{E.tg_emoji('📟', E.USER_ID_ICON)} User ID: <code>{tk['user_id']}</code>\n\n"
        f"{E.tg_emoji('🏷', E.USERNAME_ICON)} Username: {username}\n\n"
        f"{E.tg_emoji('📝', E.EXPLANATION_ICON)} <b>Explanation:</b>\n\n{esc(tk['text'])}")
    if tk.get("accepted_by"):
        who = (mention(tk["accepted_by_id"], tk["accepted_by"])
               if tk.get("accepted_by_id") else esc(tk["accepted_by"]))
        card += f"\n\n{E.tg_emoji('✅', E.CHECK)} Accepted by {who}"
    if tk.get("rejected_by"):
        who = (mention(tk["rejected_by_id"], tk["rejected_by"])
               if tk.get("rejected_by_id") else esc(tk["rejected_by"]))
        card += f"\n\n{E.tg_emoji('❌', E.CROSS)} Rejected by {who}"
    return card


async def is_banned(context, user_id: int) -> bool:
    return await context.bot_data["db"].is_banned(user_id)


async def private_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Every non-command message sent to the bot in private."""
    msg, user = update.message, update.effective_user
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    if await is_banned(context, user.id):
        return
    data = await db.user(user.id)

    if data.get("state") == "add_admin" and user.id in cfg.owner_ids:
        from .owner import receive_admin_id
        return await receive_admin_id(update, context)

    if data.get("state") == "set_timer" and user.id in cfg.owner_ids:
        from .owner import receive_timer_minutes
        return await receive_timer_minutes(update, context)

    lang = data.get("lang", "en")
    if data.get("state") == "feedback":
        return await save_feedback(update, context, data, lang)

    if data.get("state") == "issue":
        return await create_ticket(update, context, data["issue_type"], lang)

    tk = await db.active_ticket(user.id)
    if not tk:
        return await msg.reply_html(
            t(lang, "welcome", name=esc(user.first_name)),
            reply_markup=kb.main_menu(lang, cfg, user.id in cfg.owner_ids,
                                      await is_staff(context, user.id)))
    if tk["status"] == "pending":
        return await msg.reply_html(t(lang, "waiting", code=code_of(tk)))
    await relay_to_admins(update, context, tk, lang)


async def create_ticket(update, context, issue_type: str, lang: str):
    msg, user = update.message, update.effective_user
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    text = msg.text or msg.caption or ("(attachment)" if msg.effective_attachment else None)
    if not text:
        return await msg.reply_html(
            t(lang, "welcome", name=esc(user.first_name)),
            reply_markup=kb.main_menu(lang, cfg, user.id in cfg.owner_ids,
                                      await is_staff(context, user.id)))
    if len(text) > MAX_ISSUE:
        return await msg.reply_html(t(lang, "too_long"))

    tk = await db.create_ticket(user, issue_type, text)
    await db.set_user(user.id, state=None)
    if tk is None:
        active = await db.active_ticket(user.id)
        return await msg.reply_html(t(lang, "has_active", code=code_of(active)))

    card = await safe(context.bot.send_message(
        cfg.admin_group, card_text(tk), parse_mode=ParseMode.HTML,
        reply_markup=kb.accept_reject(tk["_id"])))
    if not card:
        await db.delete_ticket(tk["_id"])
        return await msg.reply_html(t(lang, "failed"))

    await db.update_ticket(tk["_id"], card_id=card.message_id)
    await db.map_message(card.message_id, tk["_id"])
    await safe(card.pin(disable_notification=False))
    if msg.effective_attachment:
        copy = await safe(msg.copy(cfg.admin_group, reply_to_message_id=card.message_id))
        if copy:
            await db.map_message(copy.message_id, tk["_id"])
    await msg.reply_html(t(lang, "created", code=tk["code"]))


async def relay_to_admins(update, context, tk: dict, lang: str):
    msg = update.message
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    header = f"{E.tg_emoji('👤', E.PERSON_HEADER)} <b>{code_of(tk)}</b> {esc(tk['name'])}"
    body = f"{header}\n{esc(msg.text)}" if msg.text and len(msg.text) <= 3900 else header
    head = await safe(context.bot.send_message(
        cfg.admin_group, body, parse_mode=ParseMode.HTML,
        reply_to_message_id=tk.get("card_id"), allow_sending_without_reply=True))
    if not head:
        return await msg.reply_html(t(lang, "not_sent"))
    await db.map_message(head.message_id, tk["_id"])
    if body == header:  # media or very long text
        copy = await safe(msg.copy(cfg.admin_group, reply_to_message_id=head.message_id))
        if not copy:
            return await msg.reply_html(t(lang, "not_sent"))
        await db.map_message(copy.message_id, tk["_id"])
    await db.add_history(tk["_id"], "user", msg.text or msg.caption or "(attachment)")
    await db.touch_ticket(tk["_id"])


async def decide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Accept / Reject buttons on the ticket card."""
    query = update.callback_query
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    admin = query.from_user
    if query.message.chat.id != cfg.admin_group or not await is_staff(context, admin.id):
        return await query.answer("You are not a support admin.", show_alert=True)

    _, action, raw = query.data.split(":")
    ticket_id = int(raw)
    name = handle_name(admin)
    if action == "accept":
        fields = {"status": "open", "accepted_at": now(), "last_activity_at": now(),
                  "accepted_by": name, "accepted_by_id": admin.id,
                  "admin_id": admin.id, "admin_name": admin.full_name}
    else:
        fields = {"status": "rejected", "active": False, "closed_at": now(),
                  "rejected_by": name, "rejected_by_id": admin.id}
    tk = await db.transition(ticket_id, "pending", **fields)
    if not tk:
        return await query.answer("Already handled.", show_alert=True)
    await query.answer()

    await safe(query.edit_message_text(card_text(tk), parse_mode=ParseMode.HTML))
    lang = await db.lang(tk["user_id"])
    if action == "accept":
        await safe(context.bot.send_message(
            tk["user_id"], t(lang, "accepted", code=code_of(tk)), parse_mode=ParseMode.HTML))
    else:
        await safe(query.message.unpin())
        await safe(context.bot.send_message(
            tk["user_id"], t(lang, "rejected", code=code_of(tk)), parse_mode=ParseMode.HTML,
            reply_markup=kb.after_close(lang)))


async def ban_from_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ban button on the ticket card: block the user from using the bot entirely."""
    query = update.callback_query
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    if query.message.chat.id != cfg.admin_group or not await is_staff(context, query.from_user.id):
        return await query.answer("You are not a support admin.", show_alert=True)
    ticket_id = int(query.data.split(":")[2])
    tk = await db.ticket(ticket_id)
    if not tk:
        return await query.answer("Ticket not found.", show_alert=True)
    uid = tk["user_id"]
    by = handle_name(query.from_user)
    shown = esc(by)
    await db.ban_user(uid, by)
    await db.log_action("ban", uid, by, cfg.admin_group)
    await db.delete_pending_all(uid)
    await query.answer(E.rich(f"✅ Banned user {uid} from the bot. By {shown}"), show_alert=True)
    await safe(query.edit_message_text(
        card_text(tk) + f"\n\n{E.tg_emoji('🚫', E.BAN_MUTE)} Banned from bot by {shown}",
        parse_mode=ParseMode.HTML, reply_markup=kb.accept_reject(ticket_id)))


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
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('⚠️', E.WARNING)} This ticket is not open. Accept it first, or it is already closed."))
    if not await is_staff(context, admin.id) or not can_handle(context, tk, admin.id):
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('🔒', E.LOCK)} Only the admin handling this ticket (or an owner) can reply."))

    lang = await db.lang(tk["user_id"])
    header = t(lang, "from_support", code=code_of(tk))
    if msg.text:
        sent = await safe(context.bot.send_message(
            tk["user_id"], f"{header}\n{esc(msg.text)}"[:4096], parse_mode=ParseMode.HTML))
    else:
        await safe(context.bot.send_message(tk["user_id"], header, parse_mode=ParseMode.HTML))
        sent = await safe(msg.copy(tk["user_id"]))
    if not sent:
        return await msg.reply_html(E.rich("⚠️ Not delivered (the user may have blocked the bot)."))
    await db.map_message(msg.message_id, ticket_id)
    await db.add_history(ticket_id, "admin", msg.text or msg.caption or "(attachment)")
    await db.touch_ticket(ticket_id)


async def solved(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/solved <ticket id>, or /solved as a reply to any message of that ticket."""
    msg, admin = update.message, update.effective_user
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    ref = parse_ticket_id(context.args[0]) if context.args else None
    if ref is None and msg.reply_to_message:
        ref = await db.ticket_for_message(msg.reply_to_message.message_id)
    if ref is None:
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('✅', E.CHECK)} Use <code>/solved &lt;ticket id&gt;</code>, or reply to the ticket message with <code>/solved</code>"))

    tk = await db.ticket(ref)
    if not tk or tk["status"] != "open":
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('⚠️', E.WARNING)} <code>{esc(str(ref))}</code> is not an open ticket."))
    if not await is_staff(context, admin.id) or not can_handle(context, tk, admin.id):
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('🔒', E.LOCK)} Only the admin handling this ticket (or an owner) can close it."))
    solved_by = handle_name(admin)
    if not await db.transition(ticket_id=tk["_id"], from_status="open", status="solved",
                               active=False, closed_at=now(), solved_by=solved_by,
                               solved_by_id=admin.id):
        return

    if tk.get("card_id"):
        await safe(context.bot.unpin_chat_message(cfg.admin_group, message_id=tk["card_id"]))
    lang = await db.lang(tk["user_id"])
    text = (t(lang, "closed", code=code_of(tk)) + "\n\n"
            + t(lang, "feedback_prompt", code=code_of(tk)))
    await safe(context.bot.send_message(
        tk["user_id"], text, parse_mode=ParseMode.HTML,
        reply_markup=kb.feedback_skip(lang)))
    await db.set_user(tk["user_id"], state="feedback", feedback_ticket=tk["_id"])
    await msg.reply_html(E.rich(
        f"{E.tg_emoji('✅', E.CHECK)} Ticket {code_of(tk)} closed."))


async def save_feedback(update, context, data: dict, lang: str):
    msg = update.message
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    ticket_id = data.get("feedback_ticket")
    tk = await db.ticket(ticket_id) if ticket_id is not None else None
    text = msg.text or msg.caption or ("(attachment)" if msg.effective_attachment else None)
    if not text:
        return await msg.reply_html(
            t(lang, "feedback_prompt", code=code_of(tk) if tk else "-"),
            reply_markup=kb.feedback_skip(lang))
    if len(text) > 3000:
        return await msg.reply_html(t(lang, "too_long"))
    if tk:
        await db.update_ticket(ticket_id, feedback=text[:3000])
    await db.clear_user_state(msg.from_user.id)
    await msg.reply_html(t(lang, "feedback_thanks"), reply_markup=kb.after_close(lang))
    if tk:
        await safe(context.bot.send_message(
            cfg.admin_group,
            f"{E.tg_emoji('💬', E.GROUP)} <b>Feedback for {code_of(tk)}</b>\n{esc(text[:3000])}",
            parse_mode=ParseMode.HTML))


async def skip_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/skip in private chat: skip the feedback prompt after a ticket closes."""
    db = context.bot_data["db"]
    uid = update.effective_user.id
    if await is_banned(context, uid):
        return
    data = await db.user(uid)
    lang = data.get("lang", "en")
    if data.get("state") != "feedback":
        return await update.message.reply_html(
            t(lang, "welcome", name=esc(update.effective_user.first_name)),
            reply_markup=kb.main_menu(lang, context.bot_data["cfg"],
                                      uid in context.bot_data["cfg"].owner_ids,
                                      await is_staff(context, uid)))
    await db.clear_user_state(uid)
    await update.message.reply_html(t(lang, "feedback_skipped"),
                                    reply_markup=kb.after_close(lang))


async def skip_feedback_callback(query, context):
    db = context.bot_data["db"]
    uid = query.from_user.id
    lang = await db.lang(uid)
    await query.answer()
    await db.clear_user_state(uid)
    from .menu import show
    await show(query, t(lang, "feedback_skipped"), kb.after_close(lang))


async def info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/info <ticket id> in the admin group: full ticket details and who solved it."""
    msg = update.message
    db = context.bot_data["db"]
    if not await is_staff(context, msg.from_user.id):
        return
    if not context.args:
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('🎫', E.TICKET)} Use <code>/info &lt;ticket id&gt;</code>, e.g. <code>/info T-6F9D54</code>"))
    ref = parse_ticket_id(context.args[0])
    if ref is None:
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('⚠️', E.WARNING)} Invalid ticket id. Use <code>T-XXXXXX</code> or the numeric id."))
    tk = await db.ticket(ref)
    if not tk:
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('❌', E.CROSS)} Ticket <code>{esc(context.args[0])}</code> not found."))
    username = f"@{esc(tk['username'])}" if tk.get("username") else "-"
    solved_by = f"@{esc(tk['solved_by'].lstrip('@'))}" if tk.get("solved_by") else "-"
    accepted_by = f"@{esc(tk['accepted_by'].lstrip('@'))}" if tk.get("accepted_by") else "-"
    lines = [
        E.rich(f"🎫 <b>Ticket {code_of(tk)}</b>"),
        "",
        f"{E.tg_emoji('📝', E.MEMO)} Issue: {TYPE_NAMES[tk['type']]}",
        f"{E.tg_emoji('✅' if tk['status'] in ('solved', 'open') else '⚠️', E.CHECK if tk['status'] in ('solved', 'open') else E.WARNING)} Status: {tk['status']}",
        f"{E.tg_emoji('⏰', E.TIMER)} Time: {ist(tk['created_at'])}",
        f"{E.tg_emoji('👤', E.USER_NAME)} Name: {mention(tk['user_id'], tk['name'])}",
        f"{E.tg_emoji('📟', E.USER_ID_ICON)} User ID: <code>{tk['user_id']}</code>",
        f"{E.tg_emoji('🏷', E.USERNAME_ICON)} Username: {username}",
        f"{E.tg_emoji('✅', E.CHECK)} Accepted by: {accepted_by}",
        f"{E.tg_emoji('👤', E.PERSON_HEADER)} Solved by: {solved_by}",
    ]
    if tk.get("feedback"):
        lines += ["", f"{E.tg_emoji('💬', E.GROUP)} <b>Feedback:</b>\n{esc(tk['feedback'])}"]
    lines += ["", f"{E.tg_emoji('📝', E.EXPLANATION_ICON)} <b>Explanation:</b>", esc(tk["text"])]
    await msg.reply_html("\n".join(lines))


async def pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    tickets = await db.pending_tickets()
    if not tickets:
        return await update.message.reply_html(E.rich("No pending tickets 🎉"))
    rows = []
    for tk in tickets:
        link = (f'<a href="{msg_link(cfg.admin_group, tk["card_id"])}">Open</a>'
                if tk.get("card_id") else "-")
        when = ist(tk["created_at"]).replace(" IST", "")
        rows.append(f"{E.tg_emoji('🎫', E.TICKET)} <code>{code_of(tk)}</code> | {when} | {link}")
    for i in range(0, len(rows), 40):
        await update.message.reply_html(
            E.rich(f"{E.tg_emoji('🎫', E.TICKET)} <b>Pending tickets: {len(rows)}</b>\n"
               f"<b>Ticket | Raised (IST) | Message</b>\n")
            + "\n".join(rows[i:i + 40]))


async def auto_close_job(context):
    """Close open tickets after an hour of silence and notify both sides."""
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    cutoff = now() - timedelta(minutes=AUTO_CLOSE_MINUTES)
    for tk in await db.stale_open_tickets(cutoff):
        if not await db.transition(tk["_id"], "open", status="expired",
                                   active=False, closed_at=now()):
            continue
        if tk.get("card_id"):
            await safe(context.bot.unpin_chat_message(cfg.admin_group, message_id=tk["card_id"]))
        code = code_of(tk)
        lang = await db.lang(tk["user_id"])
        await safe(context.bot.send_message(
            tk["user_id"], E.rich(t(lang, "auto_closed", code=code)),
            parse_mode=ParseMode.HTML, reply_markup=kb.after_close(lang)))
        await safe(context.bot.send_message(
            cfg.admin_group, E.rich(t("en", "auto_closed_admin", code=code)),
            parse_mode=ParseMode.HTML))


async def banbot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/banbot <user id> in admin group: block a user from the bot."""
    msg = update.message
    if not await is_staff(context, msg.from_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('🚫', E.CROSS)} Use <code>/banbot &lt;user id&gt;</code>"))
    uid = int(context.args[0])
    db = context.bot_data["db"]
    by = handle_name(msg.from_user)
    await db.ban_user(uid, by)
    await db.log_action("banbot", uid, by, msg.chat.id)
    await db.delete_pending_all(uid)
    await msg.reply_html(E.rich(f"🚫 Banned user <code>{uid}</code> from the bot. By {esc(by)}"))


async def unbanbot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/unbanbot <user id> in admin group: restore bot access."""
    msg = update.message
    if not await is_staff(context, msg.from_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('✅', E.CHECK)} Use <code>/unbanbot &lt;user id&gt;</code>"))
    uid = int(context.args[0])
    db = context.bot_data["db"]
    by = handle_name(msg.from_user)
    await db.unban_user(uid)
    await db.log_action("unbanbot", uid, by, msg.chat.id)
    await msg.reply_html(E.rich(f"✅ Unbanned user <code>{uid}</code> from the bot. By {esc(by)}"))
