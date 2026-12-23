"""Join verification: instant ephemeral prompt, mute, release, auto-kick."""
import asyncio
import secrets
from datetime import timedelta

from telegram import ChatMember, ChatPermissions, Update
from telegram.ext import ContextTypes

from .. import ephemeral
from .. import keyboards as kb
from ..db import now
from ..i18n import t
from ..utils import esc, is_staff, log, safe


def verify_markup(lang, cfg, token):
    return kb.Markup([[kb.Btn(t(lang, "captcha_button"),
                              url=f"{cfg.base_url}/v/{token}", style=kb.GREEN)]])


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
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    minutes = await db.kick_timer()
    cutoff = now() - timedelta(minutes=minutes)
    for p in await db.old_pending(cutoff):
        uid = p["user_id"]
        if await safe(context.bot.ban_chat_member(cfg.main_group, uid)) is None:
            log.warning("Auto-kick failed for %s (check admin rights)", uid)
            continue
        await safe(context.bot.unban_chat_member(cfg.main_group, uid))
        if p.get("ephemeral_id"):
            await ephemeral.delete(context.bot, cfg.main_group, uid, p["ephemeral_id"])
        await db.delete_pending(cfg.main_group, uid)
        log.info("Auto-kicked unverified user %s after %s min", uid, minutes)


async def on_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    change = update.chat_member
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    if change.chat.id != cfg.main_group:
        return
    old, new, user = change.old_chat_member, change.new_chat_member, change.new_chat_member.user
    was_in = old.status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR, ChatMember.OWNER) or (
        old.status == ChatMember.RESTRICTED and old.is_member)
    is_in = new.status == ChatMember.MEMBER or (new.status == ChatMember.RESTRICTED and new.is_member)
    was_out = old.status in (ChatMember.LEFT, ChatMember.BANNED) or (
        old.status == ChatMember.RESTRICTED and not old.is_member)
    if user.is_bot or user.id in cfg.owner_ids:
        return
    if was_in and not is_in:
        await db.delete_pending(cfg.main_group, user.id)
        return
    if not (was_out and is_in):
        return
    if await db.captcha_mode() == "off":
        return
    if await db.get_pending(chat_id=cfg.main_group, user_id=user.id):
        return
    # Already restricted by a human admin (not by us): leave that mute alone
    if new.status == ChatMember.RESTRICTED:
        return

    token = secrets.token_urlsafe(24)
    lang = await db.lang(user.id)
    minutes = await db.kick_timer()
    # Save first so the verify link works the instant the prompt lands.
    await db.save_pending(cfg.main_group, user.id, token=token, answer=None,
                          fails=0, locked_until=None)
    prompt = ephemeral.send(
        context.bot, cfg.main_group, user.id,
        t(lang, "captcha_prompt", name=esc(user.first_name), minutes=minutes),
        verify_markup(lang, cfg, token))
    mute = safe(context.bot.restrict_chat_member(
        cfg.main_group, user.id, ChatPermissions.no_permissions()))
    # Fire both Bot API calls concurrently so the prompt appears immediately on join.
    eid, _ = await asyncio.gather(prompt, mute)
    if eid:
        await db.save_pending(cfg.main_group, user.id, ephemeral_id=eid)


async def send_pm_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Fallback if the ephemeral prompt was missed: /start shows the verify link."""
    db, cfg = context.bot_data["db"], context.bot_data["cfg"]
    uid = update.effective_user.id
    pending = await db.get_pending(chat_id=cfg.main_group, user_id=uid)
    if pending:
        lang = await db.lang(uid)
        minutes = await db.kick_timer()
        await update.message.reply_html(
            t(lang, "captcha_prompt", name=esc(update.effective_user.first_name), minutes=minutes),
            reply_markup=verify_markup(lang, cfg, pending["token"]))


async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin group: /approve <user_id> allows a user in by hand (e.g. shared IP)."""
    msg, db, cfg = update.message, context.bot_data["db"], context.bot_data["cfg"]
    if not await is_staff(context, msg.from_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        return await msg.reply_text("Use /approve <user id>")
    user_id = int(context.args[0])
    pending = await db.get_pending(chat_id=cfg.main_group, user_id=user_id)
    if pending:
        if not await release(context.bot, db, cfg.main_group, user_id):
            return await msg.reply_text("Could not unmute. Check the bot's admin rights.")
    else:
        chat = await safe(context.bot.get_chat(cfg.main_group))
        if not chat or not chat.permissions:
            return await msg.reply_text("Could not read the group's permissions.")
        if await safe(context.bot.restrict_chat_member(
                cfg.main_group, user_id, chat.permissions,
                use_independent_chat_permissions=True)) is None:
            return await msg.reply_text("Could not unmute. Check the bot's admin rights.")
    lang = await db.lang(user_id)
    await ephemeral.send(context.bot, cfg.main_group, user_id, t(lang, "verified"))
    await msg.reply_html(f"✅ Allowed user <code>{user_id}</code>.")
