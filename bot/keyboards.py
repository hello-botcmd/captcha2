from telegram import InlineKeyboardButton, InlineKeyboardMarkup as Markup

from .i18n import t

# Button styles: "success" = green, "danger" = red, "primary" = blue
GREEN, RED, BLUE = "success", "danger", "primary"


def Btn(text, data=None, style=None, url=None):
    return InlineKeyboardButton(text, callback_data=data, url=url, style=style)


def back(lang, data="menu"):
    return [Btn(t(lang, "back"), data, RED)]


def main_menu(lang, is_owner):
    rows = [
        [Btn(t(lang, "support"), "support", BLUE)],
        [Btn(t(lang, "language"), "lang"), Btn(t(lang, "help"), "help")],
        [Btn(t(lang, "channel"), "link:channel"), Btn(t(lang, "group"), "link:group")],
    ]
    if is_owner:
        rows.append([Btn(t(lang, "owner"), "own:panel", RED)])
    return Markup(rows)


def support(lang):
    return Markup([[Btn(t(lang, "raise"), "raise", BLUE), Btn(t(lang, "mine"), "mine:0")], back(lang)])


def issue_types(lang):
    return Markup([[Btn(t(lang, f"t_{k}"), f"type:{k}")] for k in ("mute", "fraud", "other")]
                  + [back(lang, "support")])


def language(lang):
    return Markup([[Btn("English", "setlang:en", GREEN), Btn("हिन्दी", "setlang:hi", GREEN)], back(lang)])


def after_close(lang):
    return Markup([[Btn(t(lang, "another"), "raise", BLUE)], [Btn(t(lang, "mine"), "mine:0")]])


def accept_reject(ticket_id):
    return Markup([[Btn("✅ Accept", f"tk:accept:{ticket_id}", GREEN),
                    Btn("❌ Reject", f"tk:reject:{ticket_id}", RED)]])


def owner_panel():
    return Markup([
        [Btn("➕ Add admin", "own:add", GREEN), Btn("➖ Remove admin", "own:remove", RED)],
        [Btn("🧩 Captcha", "own:captcha", BLUE)],
        back("en"),
    ])


def captcha_panel(mode):
    def label(text, key):
        return f"✅ {text}" if mode == key else text
    return Markup([
        [Btn(label("Captcha OFF", "off"), "own:mode:off", RED)],
        [Btn(label("Captcha only", "simple"), "own:mode:simple", GREEN)],
        [Btn(label("Captcha + IP check", "ip"), "own:mode:ip", GREEN)],
        back("en", "own:panel"),
    ])
