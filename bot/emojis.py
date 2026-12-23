"""Telegram custom premium emoji IDs supplied by Kai."""

STATS = "6093382540784046658"          # 📊
ALERT = "6307802997715900563"          # 🚨
GLOBE = "5776233299424843260"          # 🌐
CHANNEL = "6039422865189638057"        # 📣 channel button
GROUP = "5445140257760639304"          # 💬 group button
CROWN = "5803032306213982905"          # 👑
FOLDER = "6039630677182254664"         # 📂
MEMO = "5778299625370817409"           # 📝
MUTE = "6039505337151655702"           # 🔇 mute / ban button
BACK = "5960671702059848143"           # ⬅️ back button
FRAUD = "6079878240187453652"          # 🚨 scam / fraud button
QUESTION = "5436113877181941026"       # ❓ help button
TICKET = "5800673488700183623"         # 🎫 tickets button
ADD_ADMIN = "5447224884562263112"      # ➕ add admin
REMOVE_ADMIN = "5447155993286832278"   # ➖ remove admin
WAVE = "6041921818896372382"           # 👋
ENGLISH = "5202021044105257611"        # English button
HINDI = "6082662276643425446"          # Hindi button
PIN = "6043903233338904177"            # 📌 other button
SUPPORT = "6037418554276452311"        # 📞 support button

# From the supplied premium emoji catalogs
PUZZLE = "5837069325034331827"         # 🧩 captcha
TIMER = "5445350406215465190"          # ⏰ auto kick timer
CHECK = "5444987348334965906"          # ✅
CROSS = "5445092669522996408"          # ❌
SHIELD = "6030537007350944596"         # 🛡
SOLVED_FOLDER = "5447282724886839705"  # 📂 my solved tickets
LEFT = "5447506720316225765"           # ⬅️
RIGHT = "5445350109862720603"          # ➡️
SKIP = "5444883062234053429"           # ▶️ /skip
WARNING = "5447381715293074599"        # ⚠️
CLOCK = "5850317551090800862"          # ⏰
LOCK = "6037249452824072506"           # 🔒
EDIT = "6039779802741739617"           # ✏️
PERSON_HEADER = "6035084557378654059"  # 👤 ticket card header
BAN_MUTE = "6082209831903563272"       # ban / mute button
USER_NAME = "6032994772321309200"      # 👤
USER_ID_ICON = "5447604619800770047"   # 📟
USERNAME_ICON = "5888620056551625531"  # 🏷
EXPLANATION_ICON = "5444889156792646660"  # 📝


def tg_emoji(char: str, emoji_id: str) -> str:
    """Render a custom emoji inside an HTML message (never in button text)."""
    return f'<tg-emoji emoji-id="{emoji_id}">{char}</tg-emoji>'
