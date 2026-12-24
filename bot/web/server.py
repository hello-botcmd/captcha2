"""Captcha web pages (served from the same event loop as the bot)."""
import asyncio
import hashlib
import hmac
import ipaddress
import re
from datetime import timedelta

from aiohttp import web

from .. import ephemeral
from .. import emojis as E
from ..db import now, pending_deadline, user_hash
from ..handlers.captcha import release
from ..i18n import t
from ..utils import esc, log, safe
from .image import new_answer, render

MAX_FAILS = 10
HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}

STYLE = """
:root{--bg:#050816;--blue:#168BFF;--violet:#8B35FF;--text:#F5F7FF;--muted:#9AA8C7}
*{box-sizing:border-box}
html,body{min-height:100%;margin:0}
body{
  font-family:'Inter','DM Sans',system-ui,-apple-system,sans-serif;
  background:var(--bg);color:var(--text);
  display:flex;align-items:center;justify-content:center;
  padding:32px 18px;position:relative;overflow-x:hidden;
  -webkit-font-smoothing:antialiased;
}
body::before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
  background:
    radial-gradient(ellipse 58% 48% at 16% 18%,rgba(22,139,255,.20),transparent 68%),
    radial-gradient(ellipse 56% 52% at 84% 82%,rgba(139,53,255,.20),transparent 68%),
    radial-gradient(ellipse 42% 34% at 50% 50%,rgba(22,139,255,.08),transparent 72%);
}
body::after{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.42;
  background-image:
    radial-gradient(1px 1px at 12% 14%,rgba(245,247,255,.65),transparent),
    radial-gradient(1px 1px at 28% 72%,rgba(22,139,255,.85),transparent),
    radial-gradient(1px 1px at 74% 22%,rgba(139,53,255,.85),transparent),
    radial-gradient(1px 1px at 88% 64%,rgba(245,247,255,.55),transparent),
    radial-gradient(1px 1px at 44% 88%,rgba(22,139,255,.65),transparent),
    radial-gradient(1px 1px at 62% 10%,rgba(245,247,255,.45),transparent),
    radial-gradient(1px 1px at 8% 54%,rgba(139,53,255,.70),transparent),
    radial-gradient(1px 1px at 92% 34%,rgba(22,139,255,.55),transparent);
  background-size:420px 420px;
}
main{
  position:relative;z-index:1;width:100%;max-width:456px;
  border-radius:26px;padding:42px 36px 30px;
  background:
    linear-gradient(155deg,rgba(13,22,46,.78),rgba(7,12,28,.88)) padding-box,
    linear-gradient(135deg,rgba(22,139,255,.60),rgba(139,53,255,.55) 55%,rgba(22,139,255,.25)) border-box;
  border:1px solid transparent;
  backdrop-filter:blur(26px) saturate(140%);
  -webkit-backdrop-filter:blur(26px) saturate(140%);
  box-shadow:0 28px 90px rgba(0,0,0,.55),0 0 60px rgba(22,139,255,.12);
  text-align:center;
}
.eyebrow{
  display:inline-flex;align-items:center;gap:8px;
  font-size:10.5px;font-weight:700;letter-spacing:.24em;
  color:var(--muted);text-transform:uppercase;margin-bottom:22px;
}
.eyebrow i{width:6px;height:6px;border-radius:50%;background:var(--blue);box-shadow:0 0 10px var(--blue);display:inline-block}
.expiry{
  display:inline-block;margin:-10px 0 18px;padding:5px 12px;border-radius:999px;
  font-size:11px;font-weight:600;letter-spacing:.04em;color:#C8D4F0;
  background:rgba(22,139,255,.10);border:1px solid rgba(22,139,255,.28);
}
.expiry b{color:#fff;font-variant-numeric:tabular-nums}
.shield,.success-icon{
  width:60px;height:60px;margin:0 auto 20px;border-radius:18px;
  display:flex;align-items:center;justify-content:center;
  background:linear-gradient(135deg,rgba(22,139,255,.20),rgba(139,53,255,.20));
  border:1px solid rgba(22,139,255,.35);
  box-shadow:0 0 30px rgba(22,139,255,.15);
}
.shield svg{width:30px;height:30px}
h1{font-size:27px;line-height:1.25;font-weight:700;letter-spacing:-.02em;margin:0 0 10px}
.desc{font-size:14px;line-height:1.65;color:var(--muted);margin:0 auto 28px;max-width:340px}
.challenge{
  text-align:left;padding:18px;border-radius:16px;
  background:rgba(5,8,22,.56);border:1px solid rgba(154,168,199,.14);
}
.ch-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;gap:8px}
.ch-label{display:flex;align-items:center;gap:9px;font-size:11px;font-weight:700;letter-spacing:.14em;color:var(--muted);text-transform:uppercase}
.ch-label svg{width:16px;height:16px;color:var(--blue)}
.refresh{
  border:1px solid rgba(154,168,199,.20);background:rgba(255,255,255,.04);
  color:var(--muted);border-radius:9px;padding:6px 10px;cursor:pointer;
  font-size:11.5px;font-weight:600;font-family:inherit;
  display:inline-flex;align-items:center;gap:6px;transition:.2s ease;
}
.refresh:hover{color:var(--text);border-color:rgba(22,139,255,.55);background:rgba(22,139,255,.12)}
.refresh:disabled{opacity:.5;cursor:default}
.hint{font-size:12.5px;color:var(--muted);margin:0 0 10px}
.captcha-img{
  display:block;width:100%;height:94px;object-fit:cover;
  border-radius:11px;border:1px solid rgba(245,247,255,.10);
  background:#f5f5f0;margin-bottom:12px;
}
input[name="answer"]{
  width:100%;padding:13px 14px;font-size:20px;font-weight:600;
  letter-spacing:.28em;text-align:center;color:var(--text);
  font-family:inherit;border-radius:11px;
  background:rgba(10,19,40,.85);border:1px solid rgba(22,139,255,.38);
  outline:none;transition:.2s ease;
}
input[name="answer"]::placeholder{color:rgba(154,168,199,.45);letter-spacing:.08em;font-weight:400;font-size:14px}
input[name="answer"]:focus{border-color:var(--blue);box-shadow:0 0 0 3px rgba(22,139,255,.16)}
.msg{
  margin:14px 0 0;padding:10px 12px;border-radius:10px;
  font-size:12.5px;line-height:1.5;color:#FFC2CC;
  background:rgba(255,107,122,.10);border:1px solid rgba(255,107,122,.26);
}
.msg[hidden]{display:none}
.submit{
  width:100%;margin-top:16px;padding:15px 18px;border:0;border-radius:12px;
  font-family:inherit;font-size:14.5px;font-weight:700;color:#fff;cursor:pointer;
  background:linear-gradient(100deg,var(--blue),var(--violet));
  box-shadow:0 10px 28px rgba(22,139,255,.24);
  transition:transform .2s ease,box-shadow .2s ease,filter .2s ease;
}
.submit:hover{transform:translateY(-1px);box-shadow:0 14px 34px rgba(139,53,255,.34);filter:brightness(1.06)}
.submit:active{transform:translateY(0)}
.submit:disabled{opacity:.75;cursor:wait;transform:none}
.footer{
  margin-top:26px;padding-top:18px;border-top:1px solid rgba(154,168,199,.12);
  font-size:11px;color:var(--muted);display:flex;flex-direction:column;
  align-items:center;gap:5px;letter-spacing:.02em;
}
.footer strong{color:#C8D4F0;font-weight:600;letter-spacing:.04em}
.footer svg{width:12px;height:12px;vertical-align:-2px;margin-right:5px;color:var(--blue)}
.success-icon{border-radius:50%;width:66px;height:66px}
.success-icon svg{width:32px;height:32px;color:var(--text)}
#success-state[hidden],#verify-state[hidden]{display:none}
.spinner{
  width:15px;height:15px;border:2px solid rgba(255,255,255,.35);
  border-top-color:#fff;border-radius:50%;display:inline-block;
  vertical-align:-3px;margin-right:8px;animation:spin .7s linear infinite;
}
@keyframes spin{to{transform:rotate(360deg)}}
@media (max-width:480px){
  body{padding:18px 12px}
  main{padding:32px 20px 24px;border-radius:22px}
  h1{font-size:23px}
  .desc{font-size:13px;margin-bottom:22px}
  .challenge{padding:14px}
  .captcha-img{height:80px}
}
"""

VERIFY_PAGE = """<!doctype html>
<html lang="__LANG__"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#050816">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>__STYLE__</style>
</head><body><main>
  <div id="verify-state">
    <div class="eyebrow"><i></i> SECURITY VERIFICATION</div>
    <div class="expiry" id="expiry">__TIMELEFT__</div>
    <div class="shield" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none" stroke="url(#sg)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <defs><linearGradient id="sg" x1="2" y1="2" x2="22" y2="22"><stop stop-color="#168BFF"/><stop offset="1" stop-color="#8B35FF"/></linearGradient></defs>
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>
      </svg>
    </div>
    <h1>Verify Your Identity</h1>
    <p class="desc">Complete this quick verification to continue to the group.</p>
    <div class="challenge">
      <div class="ch-head">
        <span class="ch-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/><circle cx="12" cy="12" r="3"/>
          </svg>
          CAPTCHA CHALLENGE
        </span>
        <button type="button" class="refresh" id="refresh-btn">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>
          __RETRY__
        </button>
      </div>
      <p class="hint">__HINT__</p>
      <img class="captcha-img" id="captcha-img" src="__IMG__" alt="Verification code">
      <form id="verify-form" method="post" action="__ACTION__">
        <input id="answer" name="answer" inputmode="numeric" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="8" placeholder="Enter the code" required>
        <button class="submit" id="submit-btn" type="submit">__SUBMIT__</button>
      </form>
      __ERROR_HTML__
    </div>
  </div>
  <div id="success-state" hidden>
    <div class="success-icon">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m5 13 4 4L19 7"/></svg>
    </div>
    <h1>Identity Verified</h1>
    <p class="desc">__OK__</p>
  </div>
  <div class="footer">
    <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg><strong>Protected by NFTVAULTZ</strong></span>
    <span>Secure join verification · Do not share this link</span>
  </div>
</main>
<script>
(function(){
  const form=document.getElementById('verify-form');
  const msg=document.getElementById('msg');
  const img=document.getElementById('captcha-img');
  const btn=document.getElementById('submit-btn');
  const refresh=document.getElementById('refresh-btn');
  const answer=document.getElementById('answer');
  const token='__TOKEN__';
  const deadline=Number('__DEADLINE__');
  const expiredText='__EXPIRED__';
  const expiry=document.getElementById('expiry');
  const label=btn.textContent;
  const fresh=()=>'/img/'+token+'?n='+Date.now();
  function ok(){
    document.getElementById('verify-state').hidden=true;
    document.getElementById('success-state').hidden=false;
    if(window.Telegram&&window.Telegram.WebApp){try{window.Telegram.WebApp.close();}catch(e){}}
  }
  function tick(){
    const left=Math.max(0,Math.ceil((deadline-Date.now())/1000));
    const m=String(Math.floor(left/60)).padStart(2,'0');
    const s=String(left%60).padStart(2,'0');
    if(expiry)expiry.innerHTML='__TIMELEFT_LABEL__ <b>'+m+':'+s+'</b>';
    if(left<=0){
      btn.disabled=true;refresh.disabled=true;
      if(msg){msg.textContent=expiredText;msg.hidden=false;}
      clearInterval(timer);
    }
  }
  const timer=setInterval(tick,1000);
  tick();
  form.addEventListener('submit',async e=>{
    e.preventDefault();
    btn.disabled=true;btn.innerHTML='<span class="spinner"></span>Checking...';
    if(msg)msg.hidden=true;
    try{
      const res=await fetch(form.action,{method:'POST',body:new FormData(form),headers:{'Accept':'application/json'}});
      const data=await res.json().catch(()=>({}));
      if(res.ok&&data.ok){ok();return;}
      if(msg){msg.textContent=data.error||'Verification failed. Please try again.';msg.hidden=false;}
      img.src=data.captcha||fresh();
      answer.value='';
    }catch(err){form.submit();return;}
    finally{btn.disabled=false;btn.textContent=label;}
  });
  refresh.addEventListener('click',async()=>{
    refresh.disabled=true;
    try{
      const res=await fetch('/refresh/'+token,{method:'POST',headers:{'Accept':'application/json'}});
      const data=await res.json().catch(()=>({}));
      img.src=data.captcha||fresh();
      if(msg)msg.hidden=true;
      answer.value='';
    }catch(err){location.reload();return;}
    finally{refresh.disabled=false;}
  });
})();
</script>
</body></html>"""

STATUS_PAGE = """<!doctype html>
<html lang="__LANG__"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#050816">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>__STYLE__</style>
</head><body><main>
  <div class="eyebrow"><i></i> SECURITY VERIFICATION</div>
  <div class="success-icon" aria-hidden="true">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m5 13 4 4L19 7"/></svg>
  </div>
  <h1>__HEADING__</h1>
  <p class="desc">__TEXT__</p>
  <div class="footer">
    <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg><strong>Protected by NFTVAULTZ</strong></span>
  </div>
</main></body></html>"""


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


_EMOJI_TAG = re.compile(r'<tg-emoji emoji-id="\d+">([^<]*)</tg-emoji>')


def plain(text: str) -> str:
    """Web pages are plain HTML, so unwrap custom emoji tags before escaping."""
    return esc(_EMOJI_TAG.sub(r"\1", text))


def form(lang, token, error="", image=None, deadline=None):
    err_html = (f'<p class="msg" id="msg">{plain(error)}</p>' if error
                else '<p class="msg" id="msg" hidden></p>')
    end = deadline.timestamp() if deadline else 0
    html = (VERIFY_PAGE.replace("__STYLE__", STYLE)
            .replace("__LANG__", esc(lang))
            .replace("__TITLE__", plain(t(lang, "w_title")))
            .replace("__RETRY__", plain(t(lang, "w_retry")))
            .replace("__HINT__", plain(t(lang, "w_hint")))
            .replace("__IMG__", image or f"/img/{token}?n={now().timestamp()}")
            .replace("__ACTION__", f"/v/{token}")
            .replace("__SUBMIT__", plain(t(lang, "w_submit")))
            .replace("__ERROR_HTML__", err_html)
            .replace("__OK__", plain(t(lang, "w_ok")))
            .replace("__TOKEN__", esc(token))
            .replace("__DEADLINE__", f"{end:.3f}")
            .replace("__EXPIRED__", esc(plain(t(lang, "w_expired")).replace("\n", " ")).replace("'", "\\'"))
            .replace("__TIMELEFT_LABEL__", plain(t(lang, "w_timeleft")))
            .replace("__TIMELEFT__", plain(t(lang, "w_timeleft")) + " <b>--:--</b>"))
    return web.Response(text=html, content_type="text/html", headers=HEADERS)


def message(lang, key, status=200):
    html = (STATUS_PAGE.replace("__STYLE__", STYLE)
            .replace("__LANG__", esc(lang))
            .replace("__TITLE__", plain(t(lang, "w_title")))
            .replace("__HEADING__", plain(t(lang, "w_title")))
            .replace("__TEXT__", plain(t(lang, key))))
    return web.Response(text=html, content_type="text/html", status=status, headers=HEADERS)


def wants_json(request: web.Request) -> bool:
    return "application/json" in request.headers.get("Accept", "")


def json_or_none(request: web.Request, payload: dict, status: int = 200):
    if wants_json(request):
        return web.json_response(payload, status=status, headers=HEADERS)
    return None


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

    async def deadline(self, pending):
        """Captcha stays live for the full configured auto-kick timer, never less."""
        return pending_deadline(pending, await self.db.kick_timer())

    async def rotate(self, pending):
        await self.db.save_pending(pending["chat_id"], pending["user_id"], answer=new_answer())

    async def show(self, request):
        pending, lang = await self.load(request)
        if not pending:
            return message(lang, "w_expired", 404)
        end = await self.deadline(pending)
        if now() >= end:
            return message(lang, "w_expired", 404)
        if await self.db.is_banned(pending["user_id"]):
            return message(lang, "w_error", 403)
        if not pending.get("answer"):
            await self.rotate(pending)
        return form(lang, pending["token"], deadline=end)

    async def image(self, request):
        pending, _ = await self.load(request)
        if not pending or not pending.get("answer") or now() >= await self.deadline(pending):
            raise web.HTTPNotFound()
        png = await asyncio.to_thread(render, pending["answer"])
        return web.Response(body=png, content_type="image/png", headers=HEADERS)

    async def refresh(self, request):
        pending, lang = await self.load(request)
        token = request.match_info["token"]
        if pending and now() < await self.deadline(pending):
            await self.rotate(pending)
            img = f"/img/{token}?n={now().timestamp()}"
            resp = json_or_none(request, {"ok": True, "captcha": img})
            if resp is not None:
                return resp
        else:
            resp = json_or_none(request, {"ok": False, "error": t(lang, "w_expired")}, 404)
            if resp is not None:
                return resp
        raise web.HTTPSeeOther(f"/v/{token}")

    async def submit(self, request):
        data = await request.post()
        async with self.lock:  # prevents parallel guesses against one number
            return await self.check(request, str(data.get("answer", "")).strip())

    async def deny(self, request, lang, key, status):
        resp = json_or_none(request, {"ok": False, "error": t(lang, key)}, status)
        return resp if resp is not None else message(lang, key, status)

    async def check(self, request, answer):
        pending, lang = await self.load(request)
        token = request.match_info["token"]
        if not pending:
            return await self.deny(request, lang, "w_expired", 404)
        end = await self.deadline(pending)
        if now() >= end:
            return await self.deny(request, lang, "w_expired", 404)
        chat_id, user_id = pending["chat_id"], pending["user_id"]
        if await self.db.is_banned(user_id):
            return await self.deny(request, lang, "w_error", 403)
        if pending.get("locked_until") and pending["locked_until"] > now():
            return await self.deny(request, lang, "w_locked", 429)

        expected = pending.get("answer")
        if not expected or not hmac.compare_digest(answer.encode(), expected.encode()):
            fails = pending.get("fails", 0) + 1
            if fails >= MAX_FAILS:
                await self.db.save_pending(chat_id, user_id, fails=0, answer=new_answer(),
                                           locked_until=min(now() + timedelta(minutes=10), end))
                return await self.deny(request, lang, "w_locked", 429)
            await self.db.save_pending(chat_id, user_id, fails=fails, answer=new_answer())
            error = t(lang, "w_wrong")
            resp = json_or_none(request, {"ok": False, "error": error,
                                          "captcha": f"/img/{token}?n={now().timestamp()}"}, 400)
            return resp if resp is not None else form(lang, token, error, deadline=end)

        digest = None
        u_hash = user_hash(user_id, self.cfg.secret_key)
        mode = await self.db.captcha_mode()
        if mode == "ip":
            ip = client_ip(request, self.cfg.proxy_hops)
            digest = ip_hash(ip, self.cfg.secret_key)
            if not digest:
                log.error("No public client IP (got %r). Check TRUSTED_PROXY_HOPS.", ip)
                return await self.deny(request, lang, "w_error", 500)
            if await self.db.ip_used_by_other(digest, u_hash):
                await self.report_duplicate(user_id)
                return await self.deny(request, lang, "w_ip", 403)
        if digest and not await self.db.mark_ip(digest, u_hash):
            await self.report_duplicate(user_id)
            return await self.deny(request, lang, "w_ip", 403)
        if not await release(self.app.bot, self.db, chat_id, user_id):
            return await self.deny(request, lang, "w_error", 500)
        await ephemeral.send(self.app.bot, chat_id, user_id, t(lang, "verified"))
        resp = json_or_none(request, {"ok": True})
        return resp if resp is not None else message(lang, "w_ok")

    async def report_duplicate(self, user_id: int):
        await safe(self.app.bot.send_message(
            self.cfg.admin_group,
            E.tg_emoji('⚠️', E.WARNING)
            + f" Duplicate IP blocked for user <code>{user_id}</code>.\n"
            f"To allow user id: <code>/allow {user_id}</code>", parse_mode="HTML"))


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
