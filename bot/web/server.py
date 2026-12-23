"""Captcha web pages (served from the same event loop as the bot)."""
import asyncio
import hashlib
import hmac
import ipaddress
from datetime import timedelta

from aiohttp import web

from .. import ephemeral
from ..db import now
from ..handlers.captcha import release
from ..i18n import t
from ..utils import esc, log, safe
from .image import new_answer, render

MAX_FAILS = 10
HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}

PAGE = """<!doctype html><html lang="{lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>
body{{font-family:system-ui,sans-serif;background:#17212b;color:#fff;margin:0;padding:24px;text-align:center}}
main{{max-width:360px;margin:auto}}img{{width:100%;border-radius:10px}}
input,button{{width:100%;box-sizing:border-box;font-size:20px;padding:12px;margin-top:12px;border:0;border-radius:10px}}
button{{background:#2ea043;color:#fff}}button.alt{{background:#3a4753}}.msg{{color:#ffb4a9}}
</style><main><h2>{title}</h2>{body}</main></html>"""


def client_ip(request: web.Request, hops: int) -> str:
    """With N trusted proxies, the real client is the Nth X-Forwarded-For entry from the right."""
    if hops:
        chain = [p.strip() for p in request.headers.get("X-Forwarded-For", "").split(",") if p.strip()]
        if len(chain) >= hops:
            return chain[-hops]
    return request.remote or ""


def ip_hash(ip: str, key: str) -> str | None:
    """Hash of a public IP (IPv6 is grouped by /64). None if unusable."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return None
    if not addr.is_global:
        return None
    if addr.version == 6:
        addr = ipaddress.ip_network(f"{addr}/64", strict=False).network_address
    return hmac.new(key.encode(), str(addr).encode(), hashlib.sha256).hexdigest()


def page(lang, body, status=200):
    return web.Response(text=PAGE.format(lang=lang, title=t(lang, "w_title"), body=body),
                        content_type="text/html", status=status, headers=HEADERS)


def message(lang, key, status=200):
    return page(lang, f"<p>{esc(t(lang, key))}</p>", status)


def form(lang, token, error=""):
    err = f'<p class="msg">{esc(error)}</p>' if error else ""
    return page(lang, f"""{err}<p>{esc(t(lang, 'w_hint'))}</p>
<img src="/img/{token}?n={now().timestamp()}" alt="captcha">
<form method="post" action="/v/{token}">
<input name="answer" inputmode="numeric" autocomplete="off" maxlength="8" required>
<button>{esc(t(lang, 'w_submit'))}</button></form>
<form method="post" action="/refresh/{token}"><button class="alt">{esc(t(lang, 'w_retry'))}</button></form>""")


class Captcha:
    def __init__(self, application):
        self.app = application
        self.db = application.bot_data["db"]
        self.cfg = application.bot_data["cfg"]
        self.lock = asyncio.Lock()

    async def load(self, request):
        pending = await self.db.get_pending(token=request.match_info["token"])
        lang = await self.db.lang(pending["user_id"]) if pending else "en"
        return pending, lang

    async def rotate(self, pending):
        await self.db.save_pending(pending["chat_id"], pending["user_id"], answer=new_answer())

    async def show(self, request):
        pending, lang = await self.load(request)
        if not pending:
            return message(lang, "w_expired", 404)
        if not pending.get("answer"):
            await self.rotate(pending)
        return form(lang, pending["token"])

    async def image(self, request):
        pending, _ = await self.load(request)
        if not pending or not pending.get("answer"):
            raise web.HTTPNotFound()
        png = await asyncio.to_thread(render, pending["answer"])
        return web.Response(body=png, content_type="image/png", headers=HEADERS)

    async def refresh(self, request):
        pending, _ = await self.load(request)
        if pending:
            await self.rotate(pending)
        raise web.HTTPSeeOther(f"/v/{request.match_info['token']}")

    async def submit(self, request):
        data = await request.post()
        async with self.lock:  # prevents parallel guesses against one number
            return await self.check(request, str(data.get("answer", "")).strip())

    async def check(self, request, answer):
        pending, lang = await self.load(request)
        if not pending:
            return message(lang, "w_expired", 404)
        chat_id, user_id = pending["chat_id"], pending["user_id"]
        if pending.get("locked_until") and pending["locked_until"] > now():
            return message(lang, "w_locked", 429)

        expected = pending.get("answer")
        if not expected or not hmac.compare_digest(answer.encode(), expected.encode()):
            fails = pending.get("fails", 0) + 1
            if fails >= MAX_FAILS:
                await self.db.save_pending(chat_id, user_id, fails=0, answer=new_answer(),
                                           locked_until=now() + timedelta(minutes=10))
                return message(lang, "w_locked", 429)
            await self.db.save_pending(chat_id, user_id, fails=fails, answer=new_answer())
            return form(lang, pending["token"], t(lang, "w_wrong"))

        digest = None
        mode = await self.db.captcha_mode()
        if mode == "ip":
            ip = client_ip(request, self.cfg.proxy_hops)
            digest = ip_hash(ip, self.cfg.secret_key)
            if not digest:
                log.error("No public client IP (got %r). Check TRUSTED_PROXY_HOPS.", ip)
                return message(lang, "w_error", 500)
        if not await self.db.mark_verified(chat_id, user_id, digest):
            await safe(self.app.bot.send_message(
                self.cfg.admin_group,
                f"⚠️ Duplicate IP blocked for user <code>{user_id}</code>.\n"
                f"If this is a genuine user: <code>/approve {user_id}</code>", parse_mode="HTML"))
            return message(lang, "w_ip", 403)

        if not await release(self.app.bot, self.db, chat_id, user_id):
            return message(lang, "w_error", 500)
        await ephemeral.send(self.app.bot, chat_id, user_id, t(lang, "verified"))
        return message(lang, "w_ok")


async def start(application) -> web.AppRunner:
    cfg = application.bot_data["cfg"]
    c = Captcha(application)
    app = web.Application(client_max_size=4096)
    app.add_routes([
        web.get("/v/{token}", c.show), web.post("/v/{token}", c.submit),
        web.get("/img/{token}", c.image), web.post("/refresh/{token}", c.refresh),
    ])
    # access_log=None keeps verification tokens out of the logs
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, cfg.web_host, cfg.web_port).start()
    return runner
