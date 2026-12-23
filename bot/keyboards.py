from telegram import InlineKeyboardButton, InlineKeyboardMarkup as Markup

from . import emojis as E
from .i18n import t
from .utils import IST

# Button styles: "success" = green, "danger" = red, "primary" = blue
GREEN, RED, BLUE = "success", "danger", "primary"


def Btn(text, data=None, style=None, url=None, icon=None):
    return InlineKeyboardButton(text, callback_data=data, url=url, style=style,
                                icon_custom_emoji_id=icon)


def back(lang, data="menu"):
    return [Btn(t(lang, "back"), data, RED, icon=E.BACK)]


def main_menu(lang, cfg, is_owner, is_staff=False):
    rows = [
        [Btn(t(lang, "support"), "support", BLUE, icon=E.SUPPORT)],
        [Btn(t(lang, "language"), "lang", GREEN, icon=E.GLOBE),
         Btn(t(lang, "help"), "help", GREEN, icon=E.QUESTION)],
        [Btn(t(lang, "channel"), style=RED, url=cfg.channel_link, icon=E.CHANNEL),
         Btn(t(lang, "group"), style=RED, url=cfg.group_link, icon=E.GROUP)],
    ]
    if is_staff:
        rows.append([Btn(t(lang, "my_solved"), "solvedmine:0", BLUE, icon=E.SOLVED_FOLDER)])
    if is_owner:
        rows.append([Btn(t(lang, "owner"), "own:panel", RED, icon=E.CROWN)])
    return Markup(rows)


def support(lang):
    return Markup([
        [Btn(t(lang, "raise"), "raise", BLUE, icon=E.MEMO),
         Btn(t(lang, "mine"), "mine:0", BLUE, icon=E.TICKET)],
        back(lang),
    ])


def issue_types(lang):
    return Markup([
        [Btn(t(lang, "t_mute"), "type:mute", BLUE, icon=E.MUTE)],
        [Btn(t(lang, "t_fraud"), "type:fraud", BLUE, icon=E.FRAUD)],
        [Btn(t(lang, "t_other"), "type:other", BLUE, icon=E.PIN)],
        back(lang, "support"),
    ])


def language(lang):
    return Markup([
        [Btn("English", "setlang:en", GREEN, icon=E.ENGLISH),
         Btn("हिन्दी", "setlang:hi", GREEN, icon=E.HINDI)],
        back(lang),
    ])


def after_close(lang):
    return Markup([
        [Btn(t(lang, "another"), "raise", BLUE, icon=E.MEMO)],
        [Btn(t(lang, "mine"), "mine:0", BLUE, icon=E.TICKET)],
    ])


def feedback_skip(lang):
    return Markup([[Btn("/skip", "fb:skip", BLUE, icon=E.SKIP)]])


def accept_reject(ticket_id):
    return Markup([
        [Btn("Accept", f"tk:accept:{ticket_id}", GREEN, icon=E.CHECK),
         Btn("Reject", f"tk:reject:{ticket_id}", RED, icon=E.CROSS)],
        [Btn("Ban / Mute", f"tk:mod:{ticket_id}", RED, icon=E.BAN_MUTE)],
    ])


def mod_actions(ticket_id):
    return Markup([
        [Btn("Ban", f"tk:ban:{ticket_id}", RED, icon=E.CROSS),
         Btn("Mute", f"tk:mute:{ticket_id}", BLUE, icon=E.MUTE)],
        [Btn("Back", f"tk:back:{ticket_id}", RED, icon=E.BACK)],
    ])


def owner_panel(minutes):
    return Markup([
        [Btn("Add admin", "own:add", GREEN, icon=E.ADD_ADMIN),
         Btn("Remove admin", "own:remove", RED, icon=E.REMOVE_ADMIN)],
        [Btn("Captcha", "own:captcha", BLUE, icon=E.PUZZLE)],
        [Btn(f"Auto kick timer ({minutes}m)", "own:timer", BLUE, icon=E.TIMER)],
        back("en"),
    ])


def captcha_panel(mode):
    def row(text, key, icon):
        active = mode == key
        return [Btn(("Active: " if active else "") + text, f"own:mode:{key}",
                    GREEN if active else RED, icon=icon)]
    return Markup([
        row("Captcha OFF", "off", E.CROSS),
        row("Captcha only", "simple", E.CHECK),
        row("Captcha + IP check", "ip", E.SHIELD),
        back("en", "own:panel"),
    ])


def timer_panel(minutes):
    presets = (1, 2, 5, 10, 15, 30)
    rows = [[Btn(f"{m} min" + (" (current)" if m == minutes else ""),
                 f"own:timeset:{m}", BLUE, icon=E.TIMER) for m in presets[:3]],
            [Btn(f"{m} min" + (" (current)" if m == minutes else ""),
                 f"own:timeset:{m}", BLUE, icon=E.TIMER) for m in presets[3:]],
            [Btn("Custom minutes", "own:timercustom", BLUE, icon=E.EDIT)],
            back("en", "own:panel")]
    return Markup(rows)


def solved_tickets(lang, tickets, page, total, title_key):
    rows = []
    for tk in tickets:
        date = (tk.get("closed_at") or tk["created_at"]).astimezone(IST).strftime("%d %b %Y")
        rows.append([Btn(f"{tk['code']} · {date}", f"solvedtk:{tk['_id']}:{page}",
                         BLUE, icon=E.TICKET)])
    nav = []
    if page > 0:
        nav.append(Btn("‹", f"solvedmine:{page - 1}", BLUE, icon=E.LEFT))
    if (page + 1) * 8 < total:
        nav.append(Btn("›", f"solvedmine:{page + 1}", BLUE, icon=E.RIGHT))
    if nav:
        rows.append(nav)
    rows.append(back(lang, "menu"))
    return Markup(rows)
