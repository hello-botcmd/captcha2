# Group Help Bot

Support tickets with `T-XXXXXX` codes and feedback, English/Hindi menu, owner panel, web captcha (optional IP check) and group moderation.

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
Set the mode in /start → Owner Controls → Captcha (default: ON, simple).

Every member who joins while captcha is on must solve it — solved users are never stored or exempted.
Set the auto-kick timer in /start → Owner Controls → Auto kick timer (default: 5 minutes);
unverified joiners are kicked automatically when the timer expires.

The server needs a public **HTTPS** URL (`BASE_URL`). Example Caddy config:
```
captcha.example.com {
    reverse_proxy 127.0.0.1:8080
}
```
Set `TRUSTED_PROXY_HOPS` to match your setup. A wrong value either blocks everyone after the first user
or lets users fake their IP. With a proxy, don't expose port 8080 to the internet.

**IP check limits:** many mobile users share one public IP (carrier NAT), and so do families and hostels,
so some real people will be blocked. VPN users can get around it. IP records bind a keyed IP hash to a
keyed user hash with a 24-hour TTL, so the same person rejoining from their own IP passes while a
different account on that IP is reported to the admin group as
`To allow user id: /allow <user_id>`. No raw user IDs of captcha solvers are stored.
On startup the bot re-sends ephemeral prompts for pending joiners and logs a warning if it lacks
`can_delete_messages` or `can_restrict_members` in either group. `/allow`, `/banbot` and `/unbanbot`
record the acting admin's username in `modlog`.

The captcha page stays valid for the full configured auto-kick timer (with a live countdown), and
becomes invalid at the same moment the unverified joiner is auto-kicked — e.g. a 10-minute timer keeps
the link working for 10 minutes.

## Commands
| Where | Command | Who |
|---|---|---|
| Private | /start, /help, /skip | everyone |
| Main group | /report (reply, or `user_id reason`) | everyone |
| Main group | /ban, /unban, /del | group admins with that right |
| Admin group | reply to a ticket message | handling admin or owner |
| Admin group | /solved (`T-XXXXXX` or reply) | handling admin or owner |
| Admin group | /info `T-XXXXXX` | owners and support admins |
| Admin group | /pending, /stats, /adminlist, /help | admin group members |
| Admin group | /allow `user_id` | owners and support admins |
| Admin group | /banbot `user_id`, /unbanbot `user_id` | owners and support admins |

## Behaviour to know
- A user can have only one active ticket at a time, so chat messages always go to the right one.
- Tickets use six-character hex codes like `T-6F9D54`.
- Admins reply by using Telegram's **Reply** on any message of that ticket.
- When a ticket is closed, the user writes feedback or sends /skip, then gets **Raise Another Ticket** and **My Tickets**.
- Owners and appointed support admins see **My Solved Tickets** in the private menu (ticket ID and date only); `/info T-XXXXXX` shows full details including who solved it.
- Every join in any group the bot administers (except the admin group) re-runs verification; leaving and rejoining always requires a fresh solve.
- The **Ban from Bot** button (or `/banbot <user_id>`) blocks the user from using the bot entirely without banning them from the group; `/unbanbot <user_id>` restores access.
- Open tickets with no reply for 1 hour auto-close as `expired`, with notifications to both user and admin group.
- `/report` replies land in the group as normal messages; verification prompts stay ephemeral in the group.
- Ephemeral delivery is not guaranteed by Telegram.
