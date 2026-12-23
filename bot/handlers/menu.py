"""Private chat: start, menu, language, help, ticket lists, staff solved tickets."""
from telegram import Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from .. import emojis as E
from .. import keyboards as kb
from ..i18n import t
from ..utils import esc, is_staff, ist
from .tickets import code_of

PAGE = 8


async def show(query, text, markup):
    try:
        await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=markup)
    except BadRequest as e:
        if "not modified" not in str(e).lower():
            raise


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user, db, cfg = update.effective_user, context.bot_data["db"], context.bot_data["cfg"]
    if await db.is_banned(user.id):
        return
    await db.set_user(user.id, state=None, name=user.full_name, username=user.username)
    lang = await db.lang(user.id)
    await update.message.reply_html(
        t(lang, "welcome", name=esc(user.first_name)),
        reply_markup=kb.main_menu(lang, cfg, user.id in cfg.owner_ids,
                                  await is_staff(context, user.id)))


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db = context.bot_data["db"]
    uid = update.effective_user.id
    if await db.is_banned(uid):
        return
    lang = await db.lang(uid)
    await update.message.reply_html(t(lang, "help_text"), reply_markup=kb.Markup([kb.back(lang)]))


async def admin_help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_html(t("en", "admin_help_text"))


async def ticket_list(query, context, page: int):
    db, uid = context.bot_data["db"], query.from_user.id
    lang = await db.lang(uid)
    total = await db.count_tickets({"user_id": uid})
    if not total:
        return await show(query, t(lang, "no_tickets"), kb.Markup([kb.back(lang, "support")]))
    rows = []
    for tk in await db.user_tickets(uid, page * PAGE, PAGE):
        solved = tk["status"] == "solved"
        label = f"{'🟢' if solved else '🔴'} {code_of(tk)} · {t(lang, 't_' + tk['type'])}"
        rows.append([kb.Btn(label, f"view:{tk['_id']}:{page}", kb.GREEN if solved else kb.RED)])
    nav = []
    if page > 0:
        nav.append(kb.Btn("‹", f"mine:{page - 1}", kb.BLUE, icon=E.LEFT))
    if (page + 1) * PAGE < total:
        nav.append(kb.Btn("›", f"mine:{page + 1}", kb.BLUE, icon=E.RIGHT))
    if nav:
        rows.append(nav)
    rows.append(kb.back(lang, "support"))
    await show(query, t(lang, "tickets_title"), kb.Markup(rows))


async def ticket_detail(query, context, ticket_id: int, page: int):
    db, uid = context.bot_data["db"], query.from_user.id
    lang = await db.lang(uid)
    tk = await db.ticket(ticket_id)
    if not tk or tk["user_id"] != uid:
        return
    issue = tk["text"] if len(tk["text"]) <= 2000 else tk["text"][:2000] + "…"
    text = t(lang, "detail", code=code_of(tk), type=t(lang, "t_" + tk["type"]),
             status=t(lang, "s_" + tk["status"]), created=ist(tk["created_at"]),
             accepted=ist(tk.get("accepted_at")), closed=ist(tk.get("closed_at")),
             text=esc(issue))
    if tk.get("history"):
        lines = [f"• <b>{t(lang, 'you' if h['from'] == 'user' else 'staff')}</b> "
                 f"({ist(h['at'])}): {esc(h['text'][:120])}" for h in tk["history"][-6:]]
        text += "\n\n" + t(lang, "history") + "\n" + "\n".join(lines)
    await show(query, text, kb.Markup([kb.back(lang, f"mine:{page}")]))


async def solved_ticket_list(query, context, page: int):
    db, uid = context.bot_data["db"], query.from_user.id
    if not await is_staff(context, uid):
        return
    lang = await db.lang(uid)
    total = await db.count_solved_by(uid)
    if not total:
        return await show(query, t(lang, "no_solved"), kb.Markup([kb.back(lang, "menu")]))
    tickets = await db.solved_tickets_by(uid, page * PAGE, PAGE)
    await show(query, t(lang, "my_solved_title"),
               kb.solved_tickets(lang, tickets, page, total, "my_solved_title"))


async def solved_ticket_detail(query, context, ticket_id: int, page: int):
    db, uid = context.bot_data["db"], query.from_user.id
    if not await is_staff(context, uid):
        return
    lang = await db.lang(uid)
    tk = await db.ticket(ticket_id)
    if not tk or tk["status"] != "solved":
        return
    date = ist(tk.get("closed_at") or tk["created_at"])
    solver = esc((tk.get("solved_by") or tk.get("admin_name") or "-").lstrip("@"))
    text = t(lang, "solved_detail", code=code_of(tk), date=date,
             type=t(lang, "t_" + tk["type"]), solver="@" + solver)
    await show(query, text, kb.Markup([kb.back(lang, f"solvedmine:{page}")]))


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data.startswith("fb:skip"):
        from .tickets import skip_feedback_callback
        return await skip_feedback_callback(query, context)
    if query.message.chat.type != "private":
        return
    user, db, cfg = query.from_user, context.bot_data["db"], context.bot_data["cfg"]
    if await db.is_banned(user.id):
        return
    action, _, arg = query.data.partition(":")
    lang = await db.lang(user.id)

    # Any navigation cancels a half-finished input
    await db.set_user(user.id, state=None)

    if action == "menu":
        await show(query, t(lang, "welcome", name=esc(user.first_name)),
                   kb.main_menu(lang, cfg, user.id in cfg.owner_ids,
                                await is_staff(context, user.id)))
    elif action == "support":
        await show(query, t(lang, "support_title"), kb.support(lang))
    elif action == "raise":
        active = await db.active_ticket(user.id)
        if active:
            await show(query, t(lang, "has_active", code=code_of(active)),
                       kb.Markup([kb.back(lang, "support")]))
        else:
            await show(query, t(lang, "choose_type"), kb.issue_types(lang))
    elif action == "type" and arg in ("mute", "fraud", "other"):
        await db.set_user(user.id, state="issue", issue_type=arg)
        await show(query, t(lang, "explain", type=t(lang, "t_" + arg)),
                   kb.Markup([kb.back(lang, "raise")]))
    elif action == "mine":
        await ticket_list(query, context, int(arg))
    elif action == "view":
        ticket_id, page = arg.split(":")
        await ticket_detail(query, context, int(ticket_id), int(page))
    elif action == "solvedmine":
        await solved_ticket_list(query, context, int(arg))
    elif action == "solvedtk":
        ticket_id, page = arg.split(":")
        await solved_ticket_detail(query, context, int(ticket_id), int(page))
    elif action == "lang":
        await show(query, t(lang, "lang_title"), kb.language(lang))
    elif action == "setlang" and arg in ("en", "hi"):
        await db.set_user(user.id, lang=arg)
        await show(query, t(arg, "lang_set") + "\n\n"
                   + t(arg, "welcome", name=esc(user.first_name)),
                   kb.main_menu(arg, cfg, user.id in cfg.owner_ids,
                                await is_staff(context, user.id)))
    elif action == "help":
        await show(query, t(lang, "help_text"), kb.Markup([kb.back(lang)]))
