from .emojis import (ALERT, CHECK, CHANNEL, CROSS, CROWN, EXPLANATION_ICON, FOLDER, GLOBE, GROUP,
                     LOCK, MEMO, QUESTION, SHIELD, SKIP, STATS, SUPPORT, TICKET, TIMER,
                     USER_NAME, WAVE, WARNING, rich, tg_emoji)

TEXTS = {
    "en": {
        "welcome": (
            f"{tg_emoji('👋', WAVE)} <b>Welcome {{name}}</b>\n\n"
            f"{tg_emoji('📊', STATS)} <b>Your support dashboard</b>\n"
            "Everything you need, in one place:\n\n"
            f"• {tg_emoji('📞', SUPPORT)} <b>Support</b> — raise a ticket, follow its status, chat with an admin\n"
            f"• {tg_emoji('🌐', GLOBE)} <b>Language</b> — English or हिन्दी\n"
            f"• {tg_emoji('❓', QUESTION)} <b>Help</b> — commands and step-by-step guidance\n"
            f"• {tg_emoji('📣', CHANNEL)} <b>Channel &amp; Group</b> — tap to open them directly\n\n"
            "<i>Choose an option below to get started.</i>"
        ),
        "support": "Support",
        "language": "Language",
        "help": "Help",
        "channel": "Channel",
        "group": "Group Chat",
        "back": "Back",
        "owner": "Owner Controls",
        "my_solved": "My Solved Tickets",
        "support_title": (
            f"{tg_emoji('📞', SUPPORT)} <b>Support desk</b>\n\n"
            "Pick what you need:\n"
            f"• {tg_emoji('📝', MEMO)} <b>Raise a Ticket</b> — open a new support request\n"
            f"• {tg_emoji('🎫', TICKET)} <b>My Tickets</b> — review your tickets and conversations"
        ),
        "raise": "Raise a Ticket",
        "mine": "My Tickets",
        "another": "Raise Another Ticket",
        "choose_type": (
            f"{tg_emoji('📝', MEMO)} <b>What is the issue about?</b>\n\n"
            "Select a category below so the right admin sees it."
        ),
        "t_mute": "Mute / Ban", "t_fraud": "Fraud / Scam", "t_other": "Other",
        "explain": (
            f"{tg_emoji('📝', EXPLANATION_ICON)} <b>{{type}}</b>\n\n"            "Please explain your issue in one message (text, or a photo/file with a caption).\n"
            "An admin will review it as soon as possible."
        ),
        f"too_long": f"{tg_emoji('⚠️', WARNING)} That is too long. Please keep it under 3000 characters.",
        "has_active": (
            f"{tg_emoji('⚠️', WARNING)} You already have an active ticket <b>{{code}}</b>. "
            "It must be closed before you raise another."
        ),
        "created": (
            f"{tg_emoji('✅', CHECK)} Ticket <b>{{code}}</b> created.\n\n"
            "Please wait for an admin to accept it."
        ),
        f"failed": f"{tg_emoji('❌', CROSS)} Could not reach the support team. Please try again later.",
        "waiting": (
            f"{tg_emoji('⏳', TIMER)} Ticket <b>{{code}}</b> is waiting for an admin. "
            "You can chat once it is accepted."
        ),
        "accepted": (
            f"{tg_emoji('✅', CHECK)} Ticket <b>{{code}}</b> accepted.\n\n"
            "Send your messages here and the handling admin will reply."
        ),
        f"rejected": f"{tg_emoji('❌', CROSS)} Your ticket <b>{{code}}</b> was rejected.",        "closed": (
            f"{tg_emoji('✅', CHECK)} Your ticket <b>{{code}}</b> has been closed "
            "and the problem has been marked as solved."
        ),
        "feedback_prompt": (
            f"{tg_emoji('💬', SUPPORT)} <b>How did we do?</b>\n\n"
            f"Write your feedback for ticket <b>{{code}}</b> in one message, "            "or send <code>/skip</code> to skip."
        ),
        "feedback_thanks": (
            f"{tg_emoji('✅', CHECK)} <b>Thank you for your feedback!</b>\n\n"
            "It has been shared with the support team."
        ),
        f"feedback_skipped": f"{tg_emoji('⏭', SKIP)} Feedback skipped. No problem — you can continue below.",
        f"from_support": f"{tg_emoji('💬', SUPPORT)} <b>Support ({{code}})</b>",        "not_sent": f"{tg_emoji('⚠️', WARNING)} Message not delivered. Please try again.",
        f"no_tickets": (
            f"{tg_emoji('🎫', TICKET)} You have no tickets yet.\n\n"
            "Tap <b>Raise a Ticket</b> to open your first one."
        ),
        "tickets_title": (
            f"{tg_emoji('🎫', TICKET)} <b>Your tickets</b>\n"
            "🟢 Solved · 🔴 Unsolved\n\n"
            "<i>Tap a ticket to see its full details.</i>"
        ),
        "detail": (
            f"{tg_emoji('🎫', TICKET)} <b>Ticket {{code}}</b>\n"
            f"Type: {{type}}\nStatus: {{status}}\nRaised: {{created}}\n"            f"Accepted: {{accepted}}\nClosed: {{closed}}\n\n"            f"<b>Your issue:</b>\n{{text}}"        ),
        f"history": f"{tg_emoji('💬', GROUP)} <b>Conversation (latest):</b>",
        "you": "You", "staff": "Support",
        "s_pending": "Pending", "s_open": "In progress", "s_solved": "Solved",
        "s_rejected": "Rejected", "s_expired": "Auto closed (1h inactive)",
        "auto_closed": (
            f"{tg_emoji('⏰', TIMER)} Ticket <b>{{code}}</b> was auto-closed after 1 hour without a reply.\n\n"
            "You can raise a new ticket anytime from the menu."
        ),
        "auto_closed_admin": (
            f"{tg_emoji('⏰', TIMER)} Ticket <b>{{code}}</b> was auto-closed after 1 hour of inactivity."
        ),
        "my_solved_title": (
            f"{tg_emoji('📁', FOLDER)} <b>My Solved Tickets</b>\n"
            "<i>Ticket ID · Date</i>\n\n"
            "Tap a ticket to see who solved it."
        ),
        f"no_solved": f"{tg_emoji('📂', FOLDER)} You have not solved any tickets yet.",
        "solved_detail": (
            f"{tg_emoji('🎫', TICKET)} <b>Ticket {{code}}</b>\n"
            f"Date: {{date}}\nIssue: {{type}}\n"            f"Solved by: {{solver}}"        ),
        "lang_title": f"{tg_emoji('🌐', GLOBE)} <b>Choose your language</b>\n\nSelect one below:",
        f"lang_set": f"{tg_emoji('✅', CHECK)} Language set to English.",
        "owner_title": (
            f"{tg_emoji('👑', CROWN)} <b>Owner controls</b>\n"
            f"Current auto-kick timer: <b>{{minutes}} min</b>\n\n"
            "• <b>Add / Remove admin</b> — manage support admins\n"
            f"• {tg_emoji('🧩', '5837069325034331827')} <b>Captcha</b> — join verification mode\n"
            f"• {tg_emoji('⏰', TIMER)} <b>Auto kick timer</b> — minutes before an unverified joiner is removed"
        ),
        "captcha_title": (
            f"{tg_emoji('🚨', ALERT)} <b>Captcha settings</b>\n"
            f"Current mode: <b>{{mode}}</b>\n\n"            "Every new joiner must solve the captcha, even if they solved it before."
        ),
        "timer_title": (
            f"{tg_emoji('⏰', TIMER)} <b>Auto kick timer</b>\n"
            f"Current: <b>{{minutes}} min</b>\n\n"            "An unverified member is kicked automatically after this time. "
            "Pick a preset below or send a custom number of minutes."
        ),
        "admin_help_text": (
            f"{tg_emoji('❓', QUESTION)} <b>Admin group commands</b>\n\n"
            "/pending — list waiting tickets\n"
            "/stats — ticket counts\n"
            "/solved <code>T-XXXXXX</code> — close a ticket (or reply with /solved)\n"
            "/info <code>T-XXXXXX</code> — full ticket details and who solved it\n"
            "/adminlist — support admins\n"
            "/allow <code>user_id</code> — allow a user through captcha by hand\n"
            "/banbot <code>user_id</code> — block a user from using the bot\n"
            "/unbanbot <code>user_id</code> — restore a user's bot access\n\n"
            "Reply to any message of a ticket to chat with the user. "
            "Use the <b>Ban</b> button on a ticket card to block a user from the bot."
        ),
        "help_text": (
            f"{tg_emoji('❓', QUESTION)} <b>Help &amp; commands</b>\n\n"
            "<b>Private chat</b>\n"
            "/start — open the main menu\n"
            "/help — show this help\n"
            "/skip — skip feedback after a ticket closes\n\n"
            "<b>Main group</b>\n"
            "/report — reply to a message with <code>/report reason</code>, "
            "or send <code>/report user_id reason</code>\n"
            "/ban, /unban, /del — group admins only\n\n"
            "<b>Support tickets</b>\n"
            "1. Support → Raise a Ticket, pick a type and explain.\n"
            "2. An admin accepts or rejects it.\n"
            "3. After acceptance, chat with the admin right here.\n"
            "4. When solved, leave feedback or /skip, then raise another ticket or review My Tickets."
        ),
        "captcha_prompt": (
            f"{tg_emoji('👋', WAVE)} {{name}}, verify you're human before you can chat here.\n\n"
            f"Tap the button below and finish within <b>{{minutes}} minutes</b>, "
            "or you will be removed from the group automatically."
        ),
        "captcha_button": "Verify",
        "verified": f"{tg_emoji('✅', CHECK)} Verified. You can now chat in the group.",
        "w_title": "Human verification", "w_hint": "Type the 5 digits shown in the image",
        "w_submit": "Verify & Continue", "w_retry": "New image",
        "w_wrong": "Wrong number. A new image has been generated — try again.",
        "w_ok": "Verified! You can return to Telegram.",
        "w_ip": "This network has already been used by another account. Contact a group admin.",
        "w_locked": "Too many wrong attempts. Wait for the lock timer before trying again.",
        "w_timeleft": "Verification link valid for",
        "w_expired": "This link is no longer valid. Rejoin the group or contact an admin for a new one.",
        "w_error": "Verification could not be completed. Please contact a group admin.",
        "report_sent": f"{tg_emoji('✅', CHECK)} Report sent to the admins.",
        f"report_usage": f"{tg_emoji('🚩', ALERT)} Reply to a message with /report reason, or send /report user_id reason",
        f"report_wait": f"{tg_emoji('⏰', TIMER)} Please wait a little before reporting again.",
    },
    "hi": {
        "welcome": (
            f"{tg_emoji('👋', WAVE)} <b>स्वागत है {{name}}</b>\n\n"
            f"{tg_emoji('📊', STATS)} <b>आपका सहायता डैशबोर्ड</b>\n"
            "सब कुछ एक ही जगह:\n\n"
            f"• {tg_emoji('📞', SUPPORT)} <b>सहायता</b> — टिकट बनाएँ, स्थिति देखें, एडमिन से चैट करें\n"
            f"• {tg_emoji('🌐', GLOBE)} <b>भाषा</b> — English या हिन्दी\n"
            f"• {tg_emoji('❓', QUESTION)} <b>मदद</b> — कमांड और पूरा तरीका\n"
            f"• {tg_emoji('📣', CHANNEL)} <b>चैनल और ग्रुप</b> — सीधे खोलने के लिए दबाएँ\n\n"
            "<i>शुरू करने के लिए नीचे कोई विकल्प चुनें।</i>"
        ),
        "support": "सहायता",
        "language": "भाषा",
        "help": "मदद",
        "channel": "चैनल",
        "group": "ग्रुप चैट",
        "back": "वापस",
        "owner": "ओनर कंट्रोल",
        "my_solved": "मेरे हल किए टिकट",
        "support_title": (
            f"{tg_emoji('📞', SUPPORT)} <b>सहायता डेस्क</b>\n\n"
            "अपनी ज़रूरत चुनें:\n"
            f"• {tg_emoji('📝', MEMO)} <b>टिकट बनाएँ</b> — नई सहायता बिनती दर्ज करें\n"
            f"• {tg_emoji('🎫', TICKET)} <b>मेरे टिकट</b> — अपने टिकट और बातचीत देखें"
        ),
        "raise": "टिकट बनाएँ",
        "mine": "मेरे टिकट",
        "another": "नया टिकट बनाएँ",
        "choose_type": (
            f"{tg_emoji('📝', MEMO)} <b>समस्या किस बारे में है?</b>\n\n"
            "सही एडमिन तक पहुँचाने के लिए श्रेणी चुनें।"
        ),
        "t_mute": "म्यूट / बैन", "t_fraud": "धोखाधड़ी / स्कैम", "t_other": "अन्य",
        "explain": (
            f"{tg_emoji('📝', EXPLANATION_ICON)} <b>{{type}}</b>\n\n"            "अपनी समस्या एक संदेश में बताएँ (टेक्स्ट, या कैप्शन के साथ फ़ोटो/फ़ाइल)।\n"
            "एडमिन जल्द से जल्द देखेगा।"
        ),
        f"too_long": f"{tg_emoji('⚠️', WARNING)} संदेश बहुत लंबा है। 3000 अक्षरों से कम रखें।",
        "has_active": (
            f"{tg_emoji('⚠️', WARNING)} आपका टिकट <b>{{code}}</b> पहले से चालू है। "
            "नया बनाने से पहले उसका बंद होना ज़रूरी है।"
        ),
        "created": (
            f"{tg_emoji('✅', CHECK)} टिकट <b>{{code}}</b> बन गया।\n\n"
            "एडमिन के स्वीकार करने तक प्रतीक्षा करें।"
        ),
        f"failed": f"{tg_emoji('❌', CROSS)} सहायता टीम से संपर्क नहीं हो सका। बाद में कोशिश करें।",
        "waiting": (
            f"{tg_emoji('⏳', TIMER)} टिकट <b>{{code}}</b> एडमिन की प्रतीक्षा में है। "
            "स्वीकार होने पर आप चैट कर सकेंगे।"
        ),
        "accepted": (
            f"{tg_emoji('✅', CHECK)} टिकट <b>{{code}}</b> स्वीकार हो गया।\n\n"
            "अपने संदेश यहीं भेजें, ज़िम्मेदार एडमिन जवाब देगा।"
        ),
        f"rejected": f"{tg_emoji('❌', CROSS)} आपका टिकट <b>{{code}}</b> अस्वीकार कर दिया गया।",        "closed": (
            f"{tg_emoji('✅', CHECK)} आपका टिकट <b>{{code}}</b> बंद कर दिया गया है "
            "और समस्या हल मानी गई है।"
        ),
        "feedback_prompt": (
            f"{tg_emoji('💬', SUPPORT)} <b>हमारी सेवा कैसी रही?</b>\n\n"
            f"टिकट <b>{{code}}</b> के लिए एक संदेश में अपना फ़ीडबैक लिखें, "            "या छोड़ने के लिए <code>/skip</code> भेजें।"
        ),
        "feedback_thanks": (
            f"{tg_emoji('✅', CHECK)} <b>फ़ीडबैक के लिए धन्यवाद!</b>\n\n"
            "यह सहायता टीम को भेज दिया गया है।"
        ),
        f"feedback_skipped": f"{tg_emoji('⏭', SKIP)} फ़ीडबैक छोड़ दिया गया। नीचे आगे बढ़ें।",
        f"from_support": f"{tg_emoji('💬', SUPPORT)} <b>सहायता ({{code}})</b>",        "not_sent": f"{tg_emoji('⚠️', WARNING)} संदेश नहीं पहुँचा। फिर कोशिश करें।",
        f"no_tickets": (
            f"{tg_emoji('🎫', TICKET)} अभी आपका कोई टिकट नहीं है।\n\n"
            "पहला टिकट बनाने के लिए <b>टिकट बनाएँ</b> दबाएँ।"
        ),
        "tickets_title": (
            f"{tg_emoji('🎫', TICKET)} <b>आपके टिकट</b>\n"
            "🟢 हल हो गया · 🔴 हल नहीं हुआ\n\n"
            "<i>पूरा विवरण देखने के लिए किसी टिकट को दबाएँ।</i>"
        ),
        "detail": (
            f"{tg_emoji('🎫', TICKET)} <b>टिकट {{code}}</b>\n"
            f"प्रकार: {{type}}\nस्थिति: {{status}}\nबनाया गया: {{created}}\n"            f"स्वीकार: {{accepted}}\nबंद: {{closed}}\n\n"            f"<b>आपकी समस्या:</b>\n{{text}}"        ),
        f"history": f"{tg_emoji('💬', GROUP)} <b>बातचीत (हाल की):</b>",
        "you": "आप", "staff": "सहायता",
        "s_pending": "प्रतीक्षा में", "s_open": "जारी", "s_solved": "हल हो गया", "s_rejected": "अस्वीकृत",
        "s_expired": "स्वतः बंद (1 घंटा निष्क्रिय)",
        "auto_closed": (
            f"{tg_emoji('⏰', TIMER)} टिकट <b>{{code}}</b> 1 घंटे तक कोई जवाब न मिलने पर स्वतः बंद कर दिया गया।\n\n"
            "आप मेनू से कभी भी नया टिकट बन सकते हैं।"
        ),
        "auto_closed_admin": (
            f"{tg_emoji('⏰', TIMER)} टिकट <b>{{code}}</b> 1 घंटे की निष्क्रियता के बाद स्वतः बंद कर दिया गया।"
        ),
        "my_solved_title": (
            f"{tg_emoji('📁', FOLDER)} <b>मेरे हल किए टिकट</b>\n"
            "<i>टिकट आईडी · तारीख</i>\n\n"
            "यह देखने के लिए दबाएँ कि किसने हल किया।"
        ),
        f"no_solved": f"{tg_emoji('📂', FOLDER)} आपने अभी कोई टिकट हल नहीं किया है।",
        "solved_detail": (
            f"{tg_emoji('🎫', TICKET)} <b>टिकट {{code}}</b>\n"
            f"तारीख: {{date}}\nप्रकार: {{type}}\n"            f"हल करने वाला: {{solver}}"        ),
        "lang_title": f"{tg_emoji('🌐', GLOBE)} <b>अपनी भाषा चुनें</b>\n\nनीचे एक चुनें:",
        f"lang_set": f"{tg_emoji('✅', CHECK)} भाषा हिन्दी कर दी गई।",
        "owner_title": (
            f"{tg_emoji('👑', CROWN)} <b>ओनर कंट्रोल</b>\n"
            f"वर्तमान ऑटो-किक टाइमर: <b>{{minutes}} मिनट</b>\n\n"
            "• <b>एडमिन जोड़ें / हटाएँ</b> — सहायता एडमिन प्रबंधित करें\n"
            f"• {tg_emoji('🧩', '5837069325034331827')} <b>कैप्चा</b> — जुड़ने का सत्यापन\n"
            f"• {tg_emoji('⏰', TIMER)} <b>ऑटो-किक टाइमर</b> — बिना सत्यापन वाले को हटाने का समय"
        ),
        "captcha_title": (
            f"{tg_emoji('🚨', ALERT)} <b>कैप्चा सेटिंग</b>\n"
            f"वर्तमान मोड: <b>{{mode}}</b>\n\n"            "हर नए सदस्य को कैप्चा हल करना होगा, चाहे उसने पहले भी हल किया हो।"
        ),
        "timer_title": (
            f"{tg_emoji('⏰', TIMER)} <b>ऑटो-किक टाइमर</b>\n"
            f"वर्तमान: <b>{{minutes}} मिनट</b>\n\n"            "इस समय के भीतर सत्यापन न करने वाले सदस्य को स्वतः ग्रुप से हटा दिया जाएगा। "
            "नीचे समय चुनें या अपनी पसंद के मिनट भेजें।"
        ),
        "admin_help_text": (
            f"{tg_emoji('❓', QUESTION)} <b>एडमिन ग्रुप कमांड</b>\n\n"
            "/pending — प्रतीक्षित टिकट सूची\n"
            "/stats — टिकट आँकड़े\n"
            "/solved <code>T-XXXXXX</code> — टिकट बंद करें (या रिप्लाई में /solved)\n"
            "/info <code>T-XXXXXX</code> — टिकट पूरा विवरण और हल करने वाला\n"
            "/adminlist — सहायता एडमिन\n"
            "/allow <code>user_id</code> — कैप्चा से यूज़र को मैन्युअली अनुमति दें\n"
            "/banbot <code>user_id</code> — यूज़र को बॉट से ब्लॉक करें\n"
            "/unbanbot <code>user_id</code> — यूज़र की बॉट पहुँच बहाल करें\n\n"
            "यूज़र से चैट करने के लिए टिकट के किसी भी संदेश पर रिप्लाई करें। "
            "यूज़र को बॉट से ब्लॉक करने के लिए टिकट कार्ड का <b>Ban</b> बटन दबाएँ।"
        ),
        "help_text": (
            f"{tg_emoji('❓', QUESTION)} <b>मदद और कमांड</b>\n\n"
            "<b>प्राइवेट चैट</b>\n"
            "/start — मुख्य मेनू खोलें\n"
            "/help — यह मदद देखें\n"
            "/skip — टिकट बंद होने पर फ़ीडबैक छोड़ें\n\n"
            "<b>मुख्य ग्रुप</b>\n"
            "/report — किसी संदेश पर <code>/report कारण</code> रिप्लाई करें, "
            "या <code>/report user_id कारण</code> भेजें\n"
            "/ban, /unban, /del — केवल ग्रुप एडमिन\n\n"
            "<b>सपोर्ट टिकट</b>\n"
            "1. सहायता → टिकट बनाएँ, प्रकार चुनें और समस्या बताएँ।\n"
            "2. एडमिन उसे स्वीकार या अस्वीकार करेगा।\n"
            "3. स्वीकार होने पर यहीं एडमिन से चैट करें।\n"
            "4. हल होने पर फ़ीडबैक लिखें या /skip करें, फिर नया टिकट बनाएँ या 'मेरे टिकट' देखें।"
        ),
        "captcha_prompt": (
            f"{tg_emoji('👋', WAVE)} {{name}}, यहाँ चैट करने से पहले सत्यापन करें।\n\n"
            f"नीचे दिए बटन से <b>{{minutes}} मिनट</b> के भीतर सत्यापन पूरा करें, "
            "अन्यथा आपको ग्रुप से स्वतः हटा दिया जाएगा।"
        ),
        "captcha_button": "सत्यापन करें",
        "verified": f"{tg_emoji('✅', CHECK)} सत्यापन हो गया। अब आप ग्रुप में चैट कर सकते हैं।",
        "w_title": "मानव सत्यापन", "w_hint": "चित्र में दिखी 5 अंकों की संख्या लिखें",
        "w_submit": "सत्यापित करें और आगे बढ़ें", "w_retry": "नई तस्वीर",
        "w_wrong": "गलत संख्या। नई तस्वीर बन गई है — फिर कोशिश करें।",
        "w_ok": "सत्यापन हो गया! टेलीग्राम पर लौटें।",
        "w_ip": "इस नेटवर्क से पहले ही दूसरा अकाउंट जुड़ चुका है। ग्रुप एडमिन से संपर्क करें।",
        "w_locked": "बहुत अधिक गलत प्रयास। लॉक समय समाप्त होने पर फिर कोशिश करें।",
        "w_timeleft": "सत्यापन लिंक मान्य है",
        "w_expired": "यह लिंक अब मान्य नहीं है। नए लिंक के लिए ग्रुप में फिर जुड़ें या एडमिन से संपर्क करें।",
        "w_error": "सत्यापन पूरा नहीं हो सका। ग्रुप एडमिन से संपर्क करें।",
        "report_sent": f"{tg_emoji('✅', CHECK)} रिपोर्ट एडमिन को भेज दी गई।",
        f"report_usage": f"{tg_emoji('🚩', ALERT)} किसी संदेश पर /report कारण रिप्लाई करें, या /report user_id कारण भेजें",
        f"report_wait": f"{tg_emoji('⏰', TIMER)} दोबारा रिपोर्ट करने से पहले थोड़ा रुकें।",
    },
}


def t(lang: str, key: str, **kw) -> str:
    text = TEXTS.get(lang, TEXTS["en"]).get(key) or TEXTS["en"][key]
    return rich(text.format(**kw) if kw else text)
