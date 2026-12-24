"""Owner panel: support admins, captcha mode and auto-kick timer."""
from telegram import Update
from telegram.ext import ContextTypes

from .. import emojis as E
from .. import keyboards as kb
from ..i18n import t
from ..utils import esc, safe
from .captcha import release_all
from .menu import show


async def owner_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    uid = query.from_user.id
    if uid not in cfg.owner_ids or query.message.chat.type != "private":
        return await query.answer("Owners only.", show_alert=True)
    await query.answer()
    await db.clear_user_state(uid)
    parts = query.data.split(":")
    action = parts[1]

    if action == "panel":
        minutes = await db.kick_timer()
        await show(query, t("en", "owner_title", minutes=minutes), kb.owner_panel(minutes))
    elif action == "add":
        await db.set_user(uid, state="add_admin")
        await show(query, E.rich(f"{E.tg_emoji('📟', E.USER_ID_ICON)} Send the numeric user ID of the new support admin."),
                   kb.Markup([kb.back("en", "own:panel")]))
    elif action in ("remove", "del"):
        if action == "del":
            await db.remove_admin(int(parts[2]))
        admins = await db.list_admins()
        rows = [[kb.Btn(f"{a['name']} ({a['_id']})", f"own:del:{a['_id']}", kb.RED,
                        icon=E.REMOVE_ADMIN)] for a in admins]
        rows.append(kb.back("en", "own:panel"))
        await show(query, E.rich((f"{E.tg_emoji('➖', E.REMOVE_ADMIN)} Tap an admin to remove:"
                if admins else f"{E.tg_emoji('⚠️', E.WARNING)} No support admins yet.")), kb.Markup(rows))
    elif action in ("captcha", "mode"):
        if action == "mode" and parts[2] in ("off", "simple", "ip"):
            await db.set_captcha_mode(parts[2])
            if parts[2] == "off":
                await release_all(context)
        mode = await db.captcha_mode()
        await show(query, t("en", "captcha_title", mode=mode.upper()), kb.captcha_panel(mode))
    elif action == "timer":
        minutes = await db.kick_timer()
        await show(query, t("en", "timer_title", minutes=minutes), kb.timer_panel(minutes))
    elif action == "timeset" and parts[2].isdigit():
        minutes = max(1, min(1440, int(parts[2])))
        await db.set_kick_timer(minutes)
        await show(query, t("en", "timer_title", minutes=minutes), kb.timer_panel(minutes))
    elif action == "timercustom":
        await db.set_user(uid, state="set_timer")
        await show(query, E.rich(f"{E.tg_emoji('⏰', E.TIMER)} Send the number of minutes (1–1440) for the auto-kick timer."),
                   kb.Markup([kb.back("en", "own:timer")]))


async def receive_admin_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg, db, cfg = update.message, context.bot_data["db"], context.bot_data["cfg"]
    raw = (msg.text or "").strip()
    if not raw.isdigit():
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('⚠️', E.WARNING)} Send a numeric user ID."))
    user_id = int(raw)
    member = await safe(context.bot.get_chat_member(cfg.admin_group, user_id))
    name = member.user.full_name if member else str(user_id)
    username = member.user.username if member else None
    await db.add_admin(user_id, name, username)
    await db.set_user(msg.from_user.id, state=None)
    warn = "" if member and member.status not in ("left", "kicked") else \
        "\n⚠️ This user is not in the admin group yet. Add them so they can see tickets."
    await msg.reply_html(E.rich(f"✅ Added <b>{esc(name)}</b> as support admin.{warn}"),
                         reply_markup=kb.owner_panel(await db.kick_timer()))


async def receive_timer_minutes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg, db = update.message, context.bot_data["db"]
    raw = (msg.text or "").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= 1440:
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('⏰', E.TIMER)} Send a whole number of minutes between 1 and 1440."))
    minutes = int(raw)
    await db.set_kick_timer(minutes)
    await db.clear_user_state(msg.from_user.id)
    await msg.reply_html(t("en", "timer_title", minutes=minutes),
                         reply_markup=kb.timer_panel(minutes))


async def adminlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admins = await context.bot_data["db"].list_admins()
    lines = [f"{i}. {esc(a['name'])}" + (f" (@{a['username']})" if a.get("username") else "")
             + f" - <code>{a['_id']}</code>" for i, a in enumerate(admins, 1)]
    await update.message.reply_html(E.rich(f"{E.tg_emoji('👑', E.CROWN)} <b>Support admins</b>\n"
           + ("\n".join(lines) or "None appointed yet.")))
