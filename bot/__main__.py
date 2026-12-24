import asyncio
import logging

from telegram import (BotCommand, BotCommandScopeAllPrivateChats, BotCommandScopeChat,
                      ChatMember, Update)
from telegram.ext import (Application, CallbackQueryHandler, ChatMemberHandler,
                          CommandHandler, MessageHandler, filters)

from . import config
from .db import Database
from .handlers import captcha, menu, moderation, owner, tickets
from .utils import log, safe
from .web import server


async def check_rights(bot, chat_id: int, label: str):
    member = await safe(bot.get_chat_member(chat_id, bot.id))
    if not member:
        log.warning("%s (%s): cannot read bot's member status", label, chat_id)
        return
    if getattr(member, "status", None) == ChatMember.OWNER:
        return
    for right in ("can_delete_messages", "can_restrict_members"):
        if not getattr(member, right, False):
            log.warning("%s (%s): bot lacks %s", label, chat_id, right)


async def post_init(app: Application):
    cfg = app.bot_data["cfg"]
    await app.bot_data["db"].init()
    app.bot_data["web"] = await server.start(app)
    await check_rights(app.bot, cfg.main_group, "Main group")
    await check_rights(app.bot, cfg.admin_group, "Admin group")
    await captcha.resume_pending(app)

    async def kick_loop():
        await asyncio.sleep(10)  # give join updates a moment on startup
        while True:
            try:
                await captcha.auto_kick_job(app)
                await tickets.auto_close_job(app)
            except Exception:
                log.exception("Auto-kick job failed")
            await asyncio.sleep(30)

    app.bot_data["kick_task"] = asyncio.create_task(kick_loop())

    def cmds(*pairs):
        return [BotCommand(c, d) for c, d in pairs]

    # Group scopes fail with "Chat not found" until the bot is added to those chats.
    await safe(app.bot.set_my_commands(
        cmds(("start", "Main menu"), ("help", "Help"), ("skip", "Skip feedback")),
        scope=BotCommandScopeAllPrivateChats()))
    await safe(app.bot.set_my_commands(
        cmds(("report", "Report a user or message"), ("ban", "Ban (admins)"),
             ("unban", "Unban (admins)"), ("del", "Delete a message (admins)")),
        scope=BotCommandScopeChat(cfg.main_group)))
    await safe(app.bot.set_my_commands(
        cmds(("pending", "Pending tickets"), ("stats", "Ticket stats"),
             ("solved", "Close a ticket"), ("info", "Ticket details"),
             ("adminlist", "Support admins"), ("approve", "Allow a user by ID"),
             ("banbot", "Ban from bot"), ("unbanbot", "Unban from bot"),
             ("help", "Admin commands")),
        scope=BotCommandScopeChat(cfg.admin_group)))


async def post_shutdown(app: Application):
    task = app.bot_data.get("kick_task")
    if task:
        task.cancel()
    if "web" in app.bot_data:
        await app.bot_data["web"].cleanup()
    await app.bot_data["db"].client.close()


def build(cfg, db) -> Application:
    app = (Application.builder().token(cfg.token)
           .post_init(post_init).post_shutdown(post_shutdown).build())
    app.bot_data.update(cfg=cfg, db=db)

    new = filters.UpdateType.MESSAGE  # ignore edited messages
    private = filters.ChatType.PRIVATE & new
    main = filters.Chat(cfg.main_group) & new
    admin = filters.Chat(cfg.admin_group) & new

    for name, func, where in (
        ("start", menu.start, private), ("help", menu.help_cmd, private),
        ("skip", tickets.skip_feedback, private),
        ("help", menu.admin_help_cmd, admin),
        ("report", moderation.report, main), ("ban", moderation.ban, main),
        ("unban", moderation.unban, main), ("del", moderation.delete, main),
        ("solved", tickets.solved, admin), ("pending", tickets.pending, admin),
        ("info", tickets.info, admin),
        ("stats", moderation.stats, admin), ("adminlist", owner.adminlist, admin),
        ("approve", captcha.approve, admin),
        ("banbot", tickets.banbot, admin), ("unbanbot", tickets.unbanbot, admin),
    ):
        app.add_handler(CommandHandler(name, func, filters=where))

    app.add_handler(CallbackQueryHandler(tickets.decide, pattern=r"^tk:(accept|reject):\d+$"))
    app.add_handler(CallbackQueryHandler(tickets.ban_from_bot, pattern=r"^tk:ban:\d+$"))
    app.add_handler(CallbackQueryHandler(owner.owner_callback, pattern=r"^own:"))
    app.add_handler(CallbackQueryHandler(menu.menu_callback))
    app.add_handler(ChatMemberHandler(captcha.on_member, ChatMemberHandler.CHAT_MEMBER))

    content = ~filters.COMMAND & ~filters.StatusUpdate.ALL
    app.add_handler(MessageHandler(private & content, tickets.private_message))
    app.add_handler(MessageHandler(admin & filters.REPLY & content, tickets.admin_reply))
    return app


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # request URLs contain the token
    cfg = config.load()
    app = build(cfg, Database(cfg.mongo_uri, cfg.mongo_db))
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
