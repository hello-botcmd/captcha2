# Group Help Bot

Support tickets, English/Hindi menu, owner panel, web captcha (optional IP check) and group moderation.

## Layout
```
bot/
  __main__.py      handler wiring and startup
  config.py        .env settings
  db.py            all MongoDB access
  i18n.py          English / Hindi text
  keyboards.py     buttons and colours
  ephemeral.py     ephemeral messages (raw Bot API)
  utils.py
  handlers/        menu, tickets, owner, captcha, moderation
  web/             captcha server and image
```

## Telegram setup
1. Create the bot in @BotFather.
2. Make two supergroups: the **main group** (users + admins) and the **admin group** (owners + support admins only).
3. Make the bot an **admin in both**. Main group: Ban users, Delete messages. Admin group: Pin messages.
4. Get both chat IDs (start with `-100`) and your user ID, and put them in `.env`.
5. Owners should press /start on the bot once.

## Run
```bash
cp .env.example .env      # then edit it
docker compose up -d --build
```
Without Docker (Python 3.11+, MongoDB running):
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m bot
```

## Captcha
Set the mode in /start → Owner Controls → Captcha (default: OFF).

The server needs a public **HTTPS** URL (`BASE_URL`). Example Caddy config:
```
captcha.example.com {
    reverse_proxy 127.0.0.1:8080
}
```
Set `TRUSTED_PROXY_HOPS` to match your setup. A wrong value either blocks everyone after the first user
or lets users fake their IP. With a proxy, don't expose port 8080 to the internet.

**IP check limits:** many mobile users share one public IP (carrier NAT), and so do families and hostels,
so some real people will be blocked. VPN users can get around it. Blocked attempts are reported to the
admin group, where `/approve <user_id>` lets the person in. IPs are stored only as keyed hashes.

## Commands
| Where | Command | Who |
|---|---|---|
| Private | /start, /help | everyone |
| Main group | /report (reply, or `user_id reason`) | everyone |
| Main group | /ban, /unban, /del | group admins with that right |
| Admin group | reply to a ticket message | handling admin or owner |
| Admin group | /solved (`id` or reply) | handling admin or owner |
| Admin group | /pending, /stats, /adminlist | admin group members |
| Admin group | /approve `user_id` | owners and support admins |

## Behaviour to know
- A user can have only one active ticket at a time, so chat messages always go to the right one.
- Admins reply by using Telegram's **Reply** on any message of that ticket.
- Only members who join after captcha is turned on are checked.
- If someone misses the private verify prompt, sending /start to the bot shows the link again.
- Ephemeral delivery is not guaranteed by Telegram.
