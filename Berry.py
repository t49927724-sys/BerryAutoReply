import os
import json
import time
import random
import re
import threading
from flask import Flask
import telebot
from telebot import types

# ================= CONFIGURATION (DIRECTLY SET) =================
BOT_TOKEN = "8784248371:AAGihRe60xaxo8LUCq6j-ND2ijYEz4_1V5Y"
ADMIN_ID = 8635066797
ADMIN_USERNAME = "@Tom_2k8"

BOT_NAME = "𝐋ᴇɢᴇɴᴅᴀʀʏ 𝐗 𝐓ᴏᴍ"
FORCE_CHANNEL = "@TomCommmunity"
FORCE_CHANNEL_URL = "https://t.me/TomCommmunity"

# UI Button Links & Welcome Image
WELCOME_PHOTO_URL = "https://t.me/K_STAR2K/66?embed=1"
WELCOME_PHOTO_RAW_URL = "https://t.me/K_STAR2K/66"
SUPPORT_URL = "https://t.me/K_STAR2K"
GROUP_URL = "https://t.me/Tom_Community1"
OWNER_URL = "https://t.me/Tom_2k8"

# Database Files
LEARN_FILE = "learned_replies.json"
WARN_FILE = "warnings.json"
USERS_FILE = "bot_users.json"

START_TIME = time.time()
BOT_USERNAME_CACHE = None
BOT_ID_CACHE = None

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
app = Flask(__name__)

# ================= KEEP ALIVE (RENDER + UPTIMEROBOT) =================
@app.route('/')
def home():
    return f"{BOT_NAME} is Alive and Running 24/7!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# ================= JSON DATA HANDLERS =================
def load_data(filename, default_type="dict"):
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
                if default_type == "dict" and isinstance(data, dict):
                    return data
                if default_type == "list" and isinstance(data, list):
                    return data
        except Exception:
            pass
    return {} if default_type == "dict" else []

def save_data(filename, data):
    tmp_file = f"{filename}.tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, filename)

learned_data = load_data(LEARN_FILE, "dict")
warn_data = load_data(WARN_FILE, "dict")
tracking_data = load_data(USERS_FILE, "dict")

if "users" not in tracking_data or not isinstance(tracking_data["users"], list):
    tracking_data["users"] = []
if "groups" not in tracking_data or not isinstance(tracking_data["groups"], list):
    tracking_data["groups"] = []

def get_bot_identity():
    global BOT_USERNAME_CACHE, BOT_ID_CACHE
    if BOT_USERNAME_CACHE is None or BOT_ID_CACHE is None:
        me = bot.get_me()
        BOT_USERNAME_CACHE = me.username or ""
        BOT_ID_CACHE = me.id
    return BOT_USERNAME_CACHE, BOT_ID_CACHE

def register_user(user_id):
    if user_id and user_id not in tracking_data["users"]:
        tracking_data["users"].append(user_id)
        save_data(USERS_FILE, tracking_data)

def register_group(chat_id):
    if chat_id and chat_id not in tracking_data["groups"]:
        tracking_data["groups"].append(chat_id)
        save_data(USERS_FILE, tracking_data)

def remove_group(chat_id):
    if chat_id in tracking_data["groups"]:
        tracking_data["groups"].remove(chat_id)
        save_data(USERS_FILE, tracking_data)

def format_uptime(seconds):
    seconds = int(seconds)
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)

def get_smoothness_label(ping_ms):
    if ping_ms < 250:
        return "⚡ Ultra Smooth (အလွန်သွက်လက်)"
    elif ping_ms < 600:
        return "🟢 Smooth (ပေါ့ပါးသွက်လက်)"
    else:
        return "🟡 Moderate (ပုံမှန်အခြေအနေ)"

def auto_delete_later(chat_id, message_id, delay=60):
    def _delete():
        time.sleep(delay)
        try:
            bot.delete_message(chat_id, message_id)
        except Exception:
            pass
    threading.Thread(target=_delete, daemon=True).start()

def send_welcome_card(chat_id, caption, markup):
    for photo_url in (WELCOME_PHOTO_URL, WELCOME_PHOTO_RAW_URL):
        try:
            bot.send_photo(chat_id, photo_url, caption=caption, reply_markup=markup)
            return
        except Exception:
            continue
    bot.send_message(chat_id, caption, reply_markup=markup)

# ================= DYNAMIC GROUP WELCOME MESSAGES =================
def send_dynamic_welcome(chat, member):
    group_name = chat.title or "Our Group"
    if member.username:
        user_display = f"@{member.username}"
    else:
        user_display = f"<a href='tg://user?id={member.id}'>{member.first_name}</a>"

    templates = [
        (
            f"🌸 <b>{group_name}</b> မှ နွေးထွေးစွာ ကြိုဆိုပါတယ် {user_display} ရှင့် ✨\n\n"
            f"<blockquote>💬 စည်းကမ်းလေးတွေ လိုက်နာပြီး ပျော်ပျော်ပါးပါး စကားပြောကြမယ်နော်!</blockquote>"
        ),
        (
            f"🎉 <b>{group_name}</b> မိသားစုထဲကို ရောက်ရှိလာတဲ့ {user_display} ကို ကြိုဆိုပါတယ်ရှင့် 💖\n\n"
            f"<blockquote>✨ မပျင်းရအောင် အားလုံးနဲ့ ရင်းရင်းနှီးနှီး စကားဝင်ပြောပါဦးနော်!</blockquote>"
        ),
        (
            f"👋 မင်္ဂလာပါ {user_display} ရှင့်! <b>{group_name}</b> မှ ကြိုဆိုပါတယ် 🌷\n\n"
            f"<blockquote>🚫 Link Spam များ မပို့ဘဲ ပျော်ရွှင်စွာ ပါဝင်ဆွေးနွေးနိုင်ပါတယ်ရှင့်။</blockquote>"
        ),
        (
            f"✨ <b>{group_name}</b> မှ ကြိုဆိုလိုက်ပါတယ် {user_display} ရှင့် 🥰\n\n"
            f"<blockquote>💫 အချင်းချင်း ချစ်ချစ်ခင်ခင် စကားပြောရင်း ပျော်ရွှင်ပါစေနော်!</blockquote>"
        )
    ]

    welcome_text = random.choice(templates)
    try:
        sent = bot.send_message(chat.id, welcome_text)
        auto_delete_later(chat.id, sent.message_id, delay=60)
    except Exception:
        pass

# ================= FORCE SUBSCRIBE CHECK =================
def is_subscribed(user_id):
    if user_id == ADMIN_ID:
        return True
    try:
        member = bot.get_chat_member(FORCE_CHANNEL, user_id)
        return member.status in ["creator", "administrator", "member", "restricted"]
    except Exception:
        return True

def send_force_join(chat_id, user_name):
    markup = types.InlineKeyboardMarkup()
    btn_join = types.InlineKeyboardButton("📢 Join Channel", url=FORCE_CHANNEL_URL)
    btn_check = types.InlineKeyboardButton("✅ Joined / Check", callback_data="check_sub")
    markup.add(btn_join)
    markup.add(btn_check)

    text = (
        f"👋 မင်္ဂလာပါ <b>{user_name}</b>!\n\n"
        f"<b>{BOT_NAME}</b> ကို အသုံးပြုရန် ကျွန်ုပ်တို့၏ Channel ကို အရင်ဆုံး Join ပေးရပါမည်။\n\n"
        f"👉 Channel: {FORCE_CHANNEL}"
    )
    bot.send_message(chat_id, text, reply_markup=markup)

# ================= HELPER FUNCTIONS =================
def is_admin(chat_id, user_id):
    if user_id == ADMIN_ID:
        return True
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ["creator", "administrator"]
    except Exception:
        return False

def contains_link_or_mention(text):
    if not text:
        return False
    return bool(re.search(r"(https?://|t\.me/|www\.|@[a-zA-Z0-9_]{4,})", text, re.IGNORECASE))

def has_spam(message):
    text = message.text or message.caption or ""
    if contains_link_or_mention(text):
        return True, "Link / Username Spam"
    if message.forward_from or message.forward_from_chat or message.forward_sender_name:
        return True, "Forwarded Message Spam"
    entities = message.entities or message.caption_entities or []
    for ent in entities:
        if ent.type in ["url", "text_link", "mention"]:
            return True, "Promotional Link/Mention"
    return False, None

def check_user_bio(user_id):
    try:
        chat_info = bot.get_chat(user_id)
        bio = chat_info.bio or ""
        if contains_link_or_mention(bio):
            return True
    except Exception:
        pass
    return False

def add_warning_and_check_mute(chat_id, user, reason):
    chat_key = str(chat_id)
    user_key = str(user.id)

    if chat_key not in warn_data:
        warn_data[chat_key] = {}
    warn_data[chat_key][user_key] = warn_data[chat_key].get(user_key, 0) + 1
    save_data(WARN_FILE, warn_data)

    count = warn_data[chat_key][user_key]
    mention = f"<a href='tg://user?id={user.id}'>{user.first_name}</a>"

    if count >= 3:
        try:
            permissions = types.ChatPermissions(can_send_messages=False)
            bot.restrict_chat_member(chat_id, user.id, permissions=permissions)
            warn_data[chat_key][user_key] = 0
            save_data(WARN_FILE, warn_data)
            bot.send_message(
                chat_id,
                f"🔇 {mention} သည် စည်းကမ်းဖောက်ဖျက်မှု <b>(3/3 Warnings)</b> ပြည့်သွားပါသဖြင့် <b>Auto Mute</b> ပြုလုပ်လိုက်ပါပြီ။\n"
                f"📌 အကြောင်းအရင်း: {reason}"
            )
        except Exception:
            bot.send_message(
                chat_id,
                f"⚠️ {mention} Warning (3/3) ပြည့်ပါပြီ။ (Bot ကို Admin Permission အပြည့်ပေးထားရန် လိုအပ်ပါသည်)"
            )
    else:
        bot.send_message(
            chat_id,
            f"🚫 {mention} ၏ မက်ဆေ့ချ်ကို ဖျက်လိုက်ပါပြီ။\n"
            f"⚠️ Warning: <b>{count}/3</b>\n"
            f"📌 အကြောင်းအရင်း: {reason}"
        )

# ================= START MENU UI =================
def get_start_ui(user_name, lang="EN"):
    bot_username, _ = get_bot_identity()
    add_group_url = f"https://t.me/{bot_username}?startgroup=true"

    if lang == "MM":
        caption = (
            f"<b>Hello {user_name}!</b>\n\n"
            f"<blockquote><b>၂၄ နာရီ မအိပ်ဘဲ Group ထဲမှာ စကားပြောပေးမယ့် {BOT_NAME} မှ ကြိုဆိုပါတယ်။</b>\n\n"
            f"• မန်ဘာများနှင့် သဘာဝကျကျ စကားပြန်လည်ပြောဆိုပေးခြင်း။\n\n"
            f"• Group မပျင်းရအောင် စကားဝိုင်းကို အမြဲတက်ကြွစေခြင်း။\n\n"
            f"• Spam Link များ၊ Bio Link များနှင့် Forward စာများကို အလိုအလျောက် ဖျက်ပေးခြင်း။</blockquote>"
        )
    else:
        caption = (
            f"<b>Hello {user_name}!</b>\n\n"
            f"<blockquote><b>Remains active 24/7 to keep the conversation flowing.</b>\n\n"
            f"• PROVIDES NATURAL AND ENGAGING CONVERSATIONAL RESPONSES.\n\n"
            f"• KEEPS THE GROUP LIVELY AND ENTERTAINS MEMBERS TO PREVENT BOREDOM.\n\n"
            f"• AUTOMATICALLY REMOVES SPAM—SUCH AS PROMOTIONAL LINKS, USERNAMES, AND FORWARDED MESSAGES.</blockquote>"
        )

    markup = types.InlineKeyboardMarkup(row_width=2)
    try:
        btn_support = types.InlineKeyboardButton("💬 Support", url=SUPPORT_URL, style="success")
        btn_group = types.InlineKeyboardButton("👥 Group", url=GROUP_URL, style="success")
        btn_owner = types.InlineKeyboardButton("👑 Owner", url=OWNER_URL, style="danger")
        btn_lang = types.InlineKeyboardButton("🌐 Language", callback_data=f"toggle_lang_{lang}", style="primary")
        btn_add = types.InlineKeyboardButton("➕ Add to Group", url=add_group_url, style="danger")
    except TypeError:
        btn_support = types.InlineKeyboardButton("💬 Support", url=SUPPORT_URL)
        btn_group = types.InlineKeyboardButton("👥 Group", url=GROUP_URL)
        btn_owner = types.InlineKeyboardButton("👑 Owner", url=OWNER_URL)
        btn_lang = types.InlineKeyboardButton("🌐 Language", callback_data=f"toggle_lang_{lang}")
        btn_add = types.InlineKeyboardButton("➕ Add to Group", url=add_group_url)

    markup.add(btn_support, btn_group)
    markup.add(btn_owner, btn_lang)
    markup.add(btn_add)
    return caption, markup

def build_status_ui():
    t0 = time.perf_counter()
    try:
        bot.get_me()
    except Exception:
        pass
    ping_ms = round((time.perf_counter() - t0) * 1000, 1)

    total_users = len(tracking_data.get("users", []))
    total_groups = len(tracking_data.get("groups", []))
    total_keywords = len(learned_data)
    total_replies = sum(len(v) for v in learned_data.values())
    uptime_str = format_uptime(time.time() - START_TIME)
    smooth_status = get_smoothness_label(ping_ms)

    text = (
        f"✨ <b>{BOT_NAME} — LIVE MONITOR</b>\n\n"
        f"<blockquote>"
        f"👤 <b>Total Users:</b> <code>{total_users}</code>\n"
        f"👥 <b>Active Groups:</b> <code>{total_groups}</code>\n"
        f"⚡ <b>Ping / Speed:</b> <code>{ping_ms} ms</code>\n"
        f"🚀 <b>Performance:</b> <b>{smooth_status}</b>\n"
        f"⏱️ <b>Uptime:</b> <code>{uptime_str}</code>\n"
        f"🧠 <b>Filtered Words:</b> <code>{total_keywords}</code> (<code>{total_replies}</code> replies)"
        f"</blockquote>\n"
        f"👑 <b>Admin:</b> {ADMIN_USERNAME}"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    try:
        btn_refresh = types.InlineKeyboardButton("🔄 Refresh Status", callback_data="refresh_status", style="primary")
        btn_panel = types.InlineKeyboardButton("📢 Broadcast Guide", callback_data="admin_bcast_help", style="success")
    except TypeError:
        btn_refresh = types.InlineKeyboardButton("🔄 Refresh Status", callback_data="refresh_status")
        btn_panel = types.InlineKeyboardButton("📢 Broadcast Guide", callback_data="admin_bcast_help")
    markup.add(btn_refresh, btn_panel)
    return text, markup

@bot.message_handler(commands=["start"])
def handle_start(message):
    user = message.from_user
    if message.chat.type == "private":
        register_user(user.id)
    elif message.chat.type in ["group", "supergroup"]:
        register_group(message.chat.id)

    if not is_subscribed(user.id):
        send_force_join(message.chat.id, user.first_name)
        return

    caption, markup = get_start_ui(user.first_name, "EN")
    send_welcome_card(message.chat.id, caption, markup)

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user = call.from_user
    if call.data == "check_sub":
        if is_subscribed(user.id):
            register_user(user.id)
            bot.answer_callback_query(call.id, "✅ Channel Join ထားပြီးပါပြီ!")
            bot.delete_message(call.message.chat.id, call.message.message_id)
            caption, markup = get_start_ui(user.first_name, "EN")
            send_welcome_card(call.message.chat.id, caption, markup)
        else:
            bot.answer_callback_query(call.id, "❌ Channel ကို အရင် Join ပေးပါ!", show_alert=True)

    elif call.data.startswith("toggle_lang_"):
        current_lang = call.data.split("_")[-1]
        new_lang = "MM" if current_lang == "EN" else "EN"
        caption, markup = get_start_ui(user.first_name, new_lang)
        try:
            bot.edit_message_caption(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                caption=caption,
                reply_markup=markup
            )
        except Exception:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=caption,
                reply_markup=markup
            )
        bot.answer_callback_query(call.id, f"Language switched to {new_lang}")

    elif call.data == "refresh_status":
        if user.id != ADMIN_ID:
            bot.answer_callback_query(call.id, "⛔ Admin သီးသန့် ဖြစ်ပါသည်။", show_alert=True)
            return
        text, markup = build_status_ui()
        try:
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=markup
            )
        except Exception:
            pass
        bot.answer_callback_query(call.id, "✅ Status Updated!")

    elif call.data == "admin_bcast_help":
        if user.id != ADMIN_ID:
            bot.answer_callback_query(call.id, "⛔ Admin သီးသန့် ဖြစ်ပါသည်။", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "📢 <b>Admin Broadcast အသုံးပြုနည်း</b>\n\n"
            "• <code>/broadcast မင်္ဂလာပါ အားလုံးပဲ</code> (စာသားပို့ရန်)\n"
            "• ပုံတစ်ပုံကို Caption နဲ့တကွ <code>/broadcast စာသား</code> လို့ ရိုက်ပြီး <b>Reply</b> ပြန်ပို့လျှင် ပုံပါ တစ်ခါတည်း ပို့ပေးပါမည်။\n\n"
            "✅ User များရော Bot ကို Admin ပေးထားတဲ့ Group များဆီကိုပါ လိုက်ပို့ပေးပါမည်။"
        )

# ================= ADMIN ONLY: BROADCAST & LIVE STATUS =================
def run_broadcast_worker(admin_chat_id, text_payload, photo_file_id):
    users = list(tracking_data.get("users", []))
    groups = list(tracking_data.get("groups", []))
    _, my_bot_id = get_bot_identity()

    user_ok, user_fail = 0, 0
    group_ok, group_fail = 0, 0

    for uid in users:
        try:
            if photo_file_id:
                bot.send_photo(uid, photo_file_id, caption=text_payload)
            else:
                bot.send_message(uid, text_payload)
            user_ok += 1
            time.sleep(0.05)
        except Exception:
            user_fail += 1

    for gid in groups:
        try:
            me_member = bot.get_chat_member(gid, my_bot_id)
            if me_member.status not in ["administrator", "creator"]:
                group_fail += 1
                continue

            if photo_file_id:
                bot.send_photo(gid, photo_file_id, caption=text_payload)
            else:
                bot.send_message(gid, text_payload)
            group_ok += 1
            time.sleep(0.05)
        except Exception:
            group_fail += 1

    report = (
        f"📣 <b>Broadcast Completed!</b>\n\n"
        f"<blockquote>"
        f"👤 <b>Users Sent:</b> <code>{user_ok}</code> (Failed: <code>{user_fail}</code>)\n"
        f"👥 <b>Admin Groups Sent:</b> <code>{group_ok}</code> (Failed: <code>{group_fail}</code>)"
        f"</blockquote>"
    )
    try:
        bot.send_message(admin_chat_id, report)
    except Exception:
        pass

@bot.message_handler(commands=["broadcast"])
def handle_broadcast(message):
    if message.from_user.id != ADMIN_ID:
        return

    msg_text = message.text[10:].strip()
    photo_id = None

    if message.reply_to_message:
        if message.reply_to_message.photo:
            photo_id = message.reply_to_message.photo[-1].file_id
        if not msg_text:
            msg_text = (message.reply_to_message.caption or message.reply_to_message.text or "").strip()

    if not msg_text and not photo_id:
        bot.reply_to(
            message,
            "⚠️ အသုံးပြုပုံ:\n"
            "• <code>/broadcast မင်္ဂလာပါ</code>\n"
            "• ပုံကို Reply ပြန်ပြီး <code>/broadcast Caption</code>"
        )
        return

    bot.reply_to(message, "⏳ User များနှင့် Admin Group များဆီသို့ Broadcast စတင်ပို့နေပါပြီ...")
    threading.Thread(
        target=run_broadcast_worker,
        args=(message.chat.id, msg_text, photo_id),
        daemon=True
    ).start()

@bot.message_handler(commands=["status", "stats"])
def handle_status(message):
    if message.from_user.id != ADMIN_ID:
        return
    text, markup = build_status_ui()
    bot.reply_to(message, text, reply_markup=markup)

# ================= /FILTER COMMAND (ALL USERS ALLOWED) =================
@bot.message_handler(commands=["filter"])
def handle_filter(message):
    user = message.from_user
    if message.chat.type == "private":
        register_user(user.id)
    elif message.chat.type in ["group", "supergroup"]:
        register_group(message.chat.id)

    if not is_subscribed(user.id):
        send_force_join(message.chat.id, user.first_name)
        return

    raw = message.text[7:].strip()
    if "=" not in raw:
        bot.reply_to(message, "⚠️ အသုံးပြုပုံ: <code>/filter နယူး = လပ်တယ်</code>")
        return

    q, a = raw.split("=", 1)
    q = q.strip().lower()
    a = a.strip()

    if not q or not a:
        bot.reply_to(message, "⚠️ စကားလုံးနဲ့ ပြန်ဖြေမယ့်စာ နှစ်ခုလုံး ထည့်ပေးပါ။")
        return

    if len(q) > 80 or len(a) > 150:
        bot.reply_to(message, "⚠️ စာအရှည်လွန်းနေပါသည်။ (Input 80 လုံး၊ Reply 150 လုံးအတွင်း ထည့်ပါ)")
        return

    if contains_link_or_mention(q) or contains_link_or_mention(a):
        bot.reply_to(message, "🚫 Link သို့မဟုတ် Username ပါဝင်သော Filter များ ထည့်သွင်းခွင့် မရှိပါ။")
        return

    if q not in learned_data:
        learned_data[q] = []
    if a not in learned_data[q]:
        learned_data[q].append(a)
        if len(learned_data[q]) > 10:
            learned_data[q].pop(0)
        save_data(LEARN_FILE, learned_data)

    bot.reply_to(
        message,
        f"✅ Filter မှတ်သားပြီးပါပြီ!\n"
        f"• <b>Keyword:</b> {q}\n"
        f"• <b>Auto Reply:</b> {a}\n"
        f"• <b>Added by:</b> {user.first_name}"
    )

# ================= ADMIN COMMANDS (/forget, /unmute) =================
@bot.message_handler(commands=["forget"])
def handle_forget(message):
    if not is_admin(message.chat.id, message.from_user.id):
        return
    key = message.text[7:].strip().lower()
    if not key:
        bot.reply_to(message, "⚠️ အသုံးပြုပုံ: <code>/forget နယူး</code>")
        return
    if key in learned_data:
        del learned_data[key]
        save_data(LEARN_FILE, learned_data)
        bot.reply_to(message, f"🗑️ <code>{key}</code> အတွက် မှတ်ထားသော စကားလုံးများကို ဖျက်လိုက်ပါပြီ။")
    else:
        bot.reply_to(message, f"❌ <code>{key}</code> ကို မှတ်ထားခြင်း မရှိပါ။")

@bot.message_handler(commands=["unmute", "resetwarn"])
def handle_unmute(message):
    if message.chat.type not in ["group", "supergroup"]:
        return
    if not is_admin(message.chat.id, message.from_user.id):
        return
    if not message.reply_to_message:
        bot.reply_to(message, "⚠️ Warning ပြန်ဖျက်ပေးချင်သူရဲ့ စာကို Reply ပြန်ပြီး <code>/unmute</code> လို့ ရိုက်ပါ။")
        return

    target = message.reply_to_message.from_user
    chat_key = str(message.chat.id)
    user_key = str(target.id)

    if chat_key in warn_data and user_key in warn_data[chat_key]:
        warn_data[chat_key][user_key] = 0
        save_data(WARN_FILE, warn_data)

    try:
        permissions = types.ChatPermissions(
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True
        )
        bot.restrict_chat_member(message.chat.id, target.id, permissions=permissions)
        bot.reply_to(message, f"✅ {target.first_name} ကို Mute ဖြည်ပေးပြီး Warning များကို Reset လုပ်လိုက်ပါပြီ။")
    except Exception:
        bot.reply_to(message, "✅ Warning များကို Reset လုပ်လိုက်ပါပြီ။")

# ================= BOT ADDED / REMOVED FROM GROUP TRACKER =================
@bot.my_chat_member_handler()
def handle_my_chat_member(update):
    chat = update.chat
    new_status = update.new_chat_member.status
    if chat.type in ["group", "supergroup"]:
        if new_status in ["administrator", "creator"]:
            register_group(chat.id)
        elif new_status in ["left", "kicked"]:
            remove_group(chat.id)

# ================= JOIN / LEAVE SERVICE MESSAGES & DYNAMIC WELCOME =================
@bot.message_handler(content_types=["new_chat_members", "left_chat_member"])
def handle_join_leave(message):
    if message.chat.type in ["group", "supergroup"]:
        register_group(message.chat.id)

    try:
        bot.delete_message(message.chat.id, message.message_id)
    except Exception:
        pass

    if message.new_chat_members:
        for member in message.new_chat_members:
            if member.is_bot:
                continue

            if member.id != ADMIN_ID and check_user_bio(member.id):
                add_warning_and_check_mute(message.chat.id, member, "Bio Link / Username Spam")
                continue

            send_dynamic_welcome(message.chat, member)

# ================= GROUP MESSAGE HANDLER (ANTI-SPAM + SMART AUTO LEARNING) =================
@bot.message_handler(func=lambda m: True, content_types=["text", "photo", "video", "sticker", "document", "voice", "animation"])
def handle_all_messages(message):
    if message.chat.type == "private":
        register_user(message.from_user.id)
        if not is_subscribed(message.from_user.id):
            send_force_join(message.chat.id, message.from_user.first_name)
        return

    if message.chat.type in ["group", "supergroup"]:
        register_group(message.chat.id)
        user = message.from_user
        chat_id = message.chat.id
        _, my_bot_id = get_bot_identity()

        if not is_admin(chat_id, user.id):
            spam_found, reason = has_spam(message)
            if spam_found:
                try:
                    bot.delete_message(chat_id, message.message_id)
                except Exception:
                    pass
                add_warning_and_check_mute(chat_id, user, reason)
                return

            if check_user_bio(user.id):
                try:
                    bot.delete_message(chat_id, message.message_id)
                except Exception:
                    pass
                add_warning_and_check_mute(chat_id, user, "Bio Link Spam")
                return

        if message.content_type == "text" and not message.text.startswith("/"):
            msg_text = message.text.strip().lower()

            if message.reply_to_message and message.reply_to_message.text:
                if not message.reply_to_message.from_user.is_bot:
                    trigger = message.reply_to_message.text.strip().lower()
                    reply_ans = message.text.strip()

                    if (
                        len(trigger) <= 80
                        and len(reply_ans) <= 150
                        and not contains_link_or_mention(trigger)
                        and not contains_link_or_mention(reply_ans)
                    ):
                        if trigger not in learned_data:
                            learned_data[trigger] = []
                        if reply_ans not in learned_data[trigger]:
                            learned_data[trigger].append(reply_ans)
                            if len(learned_data[trigger]) > 10:
                                learned_data[trigger].pop(0)
                            save_data(LEARN_FILE, learned_data)

            if msg_text in learned_data and learned_data[msg_text]:
                is_reply_to_bot = (
                    message.reply_to_message
                    and message.reply_to_message.from_user.id == my_bot_id
                )
                if not message.reply_to_message or is_reply_to_bot:
                    chosen_reply = random.choice(learned_data[msg_text])
                    try:
                        bot.reply_to(message, chosen_reply)
                    except Exception:
                        pass

# ================= RUN BOT & WEB SERVER =================
if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    print(f"{BOT_NAME} is starting...")
    bot.infinity_polling(
        skip_pending=True,
        allowed_updates=["message", "callback_query", "chat_member", "my_chat_member"]
    )
