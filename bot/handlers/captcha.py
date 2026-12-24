"""Join verification: instant ephemeral prompt, mute, release, auto-kick."""
import asyncio
import secrets
from datetime import timedelta

from telegram import ChatMember, ChatPermissions, Update
from telegram.ext import ContextTypes

from .. import ephemeral
from .. import emojis as E
from .. import keyboards as kb
from ..db import now, pending_deadline
from ..i18n import t
from ..utils import esc, is_staff, log, safe


def verify_markup(lang, cfg, token):
    return kb.Markup([[kb.Btn(t(lang, "captcha_button"),
                              url=f"{cfg.base_url}/v/{token}", style=kb.GREEN,
                              icon=E.LOCK)]])


def staff_name(user) -> str:
    return f"@{user.username}" if user.username else user.full_name


async def release(bot, db, chat_id: int, user_id: int) -> bool:
    """Restore the group's default permissions and clear the pending record."""
    pending = await db.get_pending(chat_id=chat_id, user_id=user_id)
    chat = await safe(bot.get_chat(chat_id))
    if not chat or not chat.permissions:
        return False
    if await safe(bot.restrict_chat_member(chat_id, user_id, chat.permissions,
                                           use_independent_chat_permissions=True)) is None:
        return False
    if pending and pending.get("ephemeral_id"):
        await ephemeral.delete(bot, chat_id, user_id, pending["ephemeral_id"])
    await db.delete_pending(chat_id, user_id)
    return True


async def release_all(context):
    db = context.bot_data["db"]
    for p in await db.all_pending():
        if not await release(context.bot, db, p["chat_id"], p["user_id"]):
            log.warning("Could not release %s", p["user_id"])


async def auto_kick_job(context):
    """Kick members who did not finish verification within the configured timer."""
    db = context.bot_data["db"]
    minutes = await db.kick_timer()
    cutoff = now() - timedelta(minutes=minutes)
    for p in await db.old_pending(cutoff):
        uid, chat_id = p["user_id"], p["chat_id"]
        if await safe(context.bot.ban_chat_member(chat_id, uid)) is None:
            log.warning("Auto-kick failed for %s (check admin rights)", uid)
            continue
        await safe(context.bot.unban_chat_member(chat_id, uid))
        if p.get("ephemeral_id"):
            await ephemeral.delete(context.bot, chat_id, uid, p["ephemeral_id"])
        await db.delete_pending(chat_id, uid)
        log.info("Auto-kicked unverified user %s after %s min", uid, minutes)


async def start_verification(context, chat_id: int, user):
    """Fresh token + mute + instant ephemeral prompt on every entry."""
    bot, db, cfg = context.bot, context.bot_data["db"], context.bot_data["cfg"]
    stale = await db.get_pending(chat_id=chat_id, user_id=user.id)
    if stale and stale.get("ephemeral_id"):
        await ephemeral.delete(bot, chat_id, user.id, stale["ephemeral_id"])
    await db.delete_pending(chat_id, user.id)

    token = secrets.token_urlsafe(24)
    lang = await db.lang(user.id)
    minutes = await db.kick_timer()
    text = t(lang, "captcha_prompt", name=esc(user.first_name), minutes=minutes)
    markup = verify_markup(lang, cfg, token)
    # Save first so the verify link resolves the instant the prompt lands.
    await db.save_pending(chat_id, user.id, token=token, answer=None,
                          fails=0, locked_until=None, first_name=user.first_name)
    prompt = ephemeral.send(bot, chat_id, user.id, text, markup)
    mute = safe(bot.restrict_chat_member(
        chat_id, user.id, ChatPermissions.no_permissions()))
    # Fire both Bot API calls concurrently so the prompt appears immediately on join.
    eid, _ = await asyncio.gather(prompt, mute)
    if eid:
        await db.save_pending(chat_id, user.id, ephemeral_id=eid)
    else:
        # Ephemeral delivery isn't guaranteed — retry in-group once, never DM.
        eid = await ephemeral.send(bot, chat_id, user.id, text, markup)
        if eid:
            await db.save_pending(chat_id, user.id, ephemeral_id=eid)
        else:
            log.warning("Could not deliver ephemeral verification prompt to %s", user.id)


async def resume_pending(context):
    """Re-send ephemeral prompts for pending joiners after a bot restart."""
    bot, db, cfg = context.bot, context.bot_data["db"], context.bot_data["cfg"]
    for p in await db.all_pending():
        uid, chat_id, token = p["user_id"], p["chat_id"], p.get("token")
        if not token:
            await db.delete_pending(chat_id, uid)
            continue
        if await db.is_banned(uid):
            await db.delete_pending(chat_id, uid)
            continue
        if now() >= pending_deadline(p, await db.kick_timer()):
            continue  # auto_kick_job handles the expired joiner
        lang = await db.lang(uid)
        minutes = await db.kick_timer()
        text = t(lang, "captcha_prompt", name=esc(p.get("first_name") or "there"), minutes=minutes)
        eid = await ephemeral.send(bot, chat_id, uid, text,
                                   verify_markup(lang, cfg, token))
        if eid:
            await db.save_pending(chat_id, uid, ephemeral_id=eid)
        await asyncio.sleep(0.05)


async def on_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    change = update.chat_member
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    chat_id = change.chat.id
    # Enforce captcha in every group the bot administers, except the staff admin group.
    if chat_id >= 0 or chat_id == cfg.admin_group:
        return
    old, new, user = change.old_chat_member, change.new_chat_member, change.new_chat_member.user
    was_in = old.status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR, ChatMember.OWNER) or (
        old.status == ChatMember.RESTRICTED and old.is_member)
    is_in = new.status == ChatMember.MEMBER or (new.status == ChatMember.RESTRICTED and new.is_member)
    was_out = old.status in (ChatMember.LEFT, ChatMember.BANNED) or (
        old.status == ChatMember.RESTRICTED and not old.is_member)
    if user.is_bot or user.id in cfg.owner_ids or await db.is_banned(user.id):
        await db.delete_pending(chat_id, user.id)
        return
    if was_in and not is_in:
        await db.delete_pending(chat_id, user.id)
        return
    if not (was_out and is_in):
        return
    if await db.captcha_mode() == "off":
        return
    await start_verification(context, chat_id, user)


async def allow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin group: /allow <user_id> allows a user in by hand (e.g. shared IP)."""
    msg, db, cfg = update.message, context.bot_data["db"], context.bot_data["cfg"]
    if not await is_staff(context, msg.from_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        return await msg.reply_html(E.rich(
            f"{E.tg_emoji('⚠️', E.WARNING)} Use <code>/allow &lt;user id&gt;</code>"))
    user_id = int(context.args[0])
    pending = await db.get_pending(user_id=user_id)
    chat_id = pending["chat_id"] if pending else cfg.main_group
    if pending:
        if not await release(context.bot, db, chat_id, user_id):
            return await msg.reply_html(E.rich(
                f"{E.tg_emoji('❌', E.CROSS)} Could not unmute. Check the bot's admin rights."))
    else:
        chat = await safe(context.bot.get_chat(chat_id))
        if not chat or not chat.permissions:
            return await msg.reply_html(E.rich(
                f"{E.tg_emoji('❌', E.CROSS)} Could not read the group's permissions."))
        if await safe(context.bot.restrict_chat_member(
                chat_id, user_id, chat.permissions,
                use_independent_chat_permissions=True)) is None:
            return await msg.reply_html(E.rich(
                f"{E.tg_emoji('❌', E.CROSS)} Could not unmute. Check the bot's admin rights."))
    by = staff_name(msg.from_user)
    await db.log_action("approve", user_id, by, msg.chat.id)
    lang = await db.lang(user_id)
    await ephemeral.send(context.bot, chat_id, user_id, t(lang, "verified"))
    await msg.reply_html(E.rich(f"✅ Allowed user <code>{user_id}</code>. By {esc(by)}"))


approve = allow  # legacy alias
