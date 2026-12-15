import os
import re
import sqlite3
import threading
import logging
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    MessageHandler,
    ChatMemberHandler,
    CommandHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

# ==========================================================
# ၁။ LOGGING & CONFIG
# ==========================================================
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("8784248371:AAGihRe60xaxo8LUCq6j-ND2ijYEz4_1V5Y")
BOT_USERNAME = os.environ.get("Berry2_auto_reply_bot", "Berry2_auto_reply_bot")
WELCOME_PHOTO_URL = os.environ.get(
    "WELCOME_PHOTO_URL", "https://t.me/K_STAR2K/66"
)

DB_FILE = "bot_data.db"
MAX_MEMORY_PER_GROUP = 100

# ==========================================================
# ၂။ SQLITE DATABASE
# ==========================================================
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_lang (
            user_id INTEGER PRIMARY KEY,
            lang TEXT DEFAULT 'my'
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS group_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER,
            trigger TEXT,
            reply TEXT,
            UNIQUE(chat_id, trigger)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS last_message (
            chat_id INTEGER PRIMARY KEY,
            user_id INTEGER,
            text TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def get_user_lang(user_id: int) -> str:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT lang FROM user_lang WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else "my"


def set_user_lang(user_id: int, lang: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_lang (user_id, lang) VALUES (?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang",
        (user_id, lang),
    )
    conn.commit()
    conn.close()


def get_last_message(chat_id: int):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_id, text FROM last_message WHERE chat_id = ?", (chat_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row


def set_last_message(chat_id: int, user_id: int, text: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO last_message (chat_id, user_id, text) VALUES (?, ?, ?) "
        "ON CONFLICT(chat_id) DO UPDATE SET user_id = excluded.user_id, text = excluded.text",
        (chat_id, user_id, text),
    )
    conn.commit()
    conn.close()


def save_group_memory(chat_id: int, trigger: str, reply: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO group_memory (chat_id, trigger, reply) VALUES (?, ?, ?) "
        "ON CONFLICT(chat_id, trigger) DO UPDATE SET reply = excluded.reply",
        (chat_id, trigger, reply),
    )

    cursor.execute(
        "SELECT COUNT(*) FROM group_memory WHERE chat_id = ?", (chat_id,)
    )
    count = cursor.fetchone()[0]
    if count > MAX_MEMORY_PER_GROUP:
        excess = count - MAX_MEMORY_PER_GROUP
        cursor.execute(
            """
            DELETE FROM group_memory
            WHERE id IN (
                SELECT id FROM group_memory
                WHERE chat_id = ?
                ORDER BY id ASC
                LIMIT ?
            )
            """,
            (chat_id, excess),
        )

    conn.commit()
    conn.close()


def get_group_reply(chat_id: int, trigger: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT reply FROM group_memory WHERE chat_id = ? AND trigger = ?",
        (chat_id, trigger),
    )
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None


# ==========================================================
# ၃။ FLASK (UptimeRobot Health Check)
# ==========================================================
flask_app = Flask(__name__)


@flask_app.route("/")
def health():
    return "OK", 200


@flask_app.route("/health")
def health2():
    return "OK", 200


# ==========================================================
# ၄။ ဘာသာစကား (မြန်မာ / အင်္ဂလိပ်)
# ==========================================================
MESSAGES = {
    "my": {
        "welcome": (
            "👋 <i>မင်္ဂလာပါ</i> <b>{name}</b> ရေ!\n\n"
            "🤖 <b>24/7 Active Assistant</b>\n"
            "ဒီ Bot က Group ထဲမှာ အမြဲမပြတ် အသက်ဝင်နေအောင် ကူညီပေးမှာပါ။\n\n"
            "➤ <b>Smart Replies</b>\n"
            "    သဘာဝကျပြီး စိတ်ဝင်စားဖွယ် စကားပြောဆိုမှုတွေကို ဖန်တီးပေးပါတယ်။\n\n"
            "➤ <b>Keep Group Alive</b>\n"
            "    Group မပျင်းရိအောင် အမြဲတမ်း စွမ်းအင်ဖြည့်ပေးပါတယ်။\n\n"
            "➤ <b>Spam Protection</b>\n"
            "    ကြော်ငြာ Link များ၊ Username များနှင့် Forward စာများကို အလိုအလျောက် ရှင်းလင်းပေးပါတယ်။"
        ),
        "btn_support": "💬 Support",
        "btn_group": "👥 Group",
        "btn_owner": "👑 Owner",
        "btn_lang": "🌐 Language",
        "btn_add": "➕ Add to Group",
        "btn_how": "📖 How to Use",
        "how_to_use": (
            "📖 <b>အသုံးပြုနည်း</b>\n\n"
            "၁။ Bot ကို သင့် Group ထဲသို့ ထည့်ပါ\n"
            "၂။ Bot ကို Admin ပေးပါ\n"
            "၃။ Group ထဲသို့ အသစ်ဝင်လာသူများကို အလိုအလျောက် ကြိုဆိုပါမည်\n"
            "၄။ User များ အချင်းချင်း ပြောဆိုသည့် စကားလုံးများကို Bot မှ အလိုအလျောက် မှတ်သားပြီး ပြန်လည်ဖြေကြားပါမည်"
        ),
        "lang_changed": "✅ ဘာသာစကားကို မြန်မာသို့ ပြောင်းလိုက်ပါပြီ။",
    },
    "en": {
        "welcome": (
            "👋 <i>Hey</i> <b>{name}</b>!\n\n"
            "🤖 <b>24/7 Active Assistant</b>\n"
            "This bot keeps your group active and engaging around the clock.\n\n"
            "➤ <b>Smart Replies</b>\n"
            "    Provides natural and engaging conversational responses.\n\n"
            "➤ <b>Keep Group Alive</b>\n"
            "    Keeps the group lively and entertains members to prevent boredom.\n\n"
            "➤ <b>Spam Protection</b>\n"
            "    Automatically removes spam — promotional links, usernames, and forwarded messages."
        ),
        "btn_support": "💬 Support",
        "btn_group": "👥 Group",
        "btn_owner": "👑 Owner",
        "btn_lang": "🌐 Language",
        "btn_add": "➕ Add to Group",
        "btn_how": "📖 How to Use",
        "how_to_use": (
            "📖 <b>How to Use</b>\n\n"
            "1. Add the bot to your group\n"
            "2. Make the bot an Admin\n"
            "3. New members will be welcomed automatically\n"
            "4. The bot learns from conversations and automatically replies when the same phrase appears again"
        ),
        "lang_changed": "✅ Language changed to English.",
    },
}


# ==========================================================
# ၅။ KEYBOARD
# ==========================================================
def get_main_keyboard(lang="my"):
    m = MESSAGES[lang]
    keyboard = [
        [
            InlineKeyboardButton(m["btn_support"], url="https://t.me/K_STAR2K"),
            InlineKeyboardButton(
                m["btn_group"], url="https://t.me/Tom_Community1"
            ),
        ],
        [
            InlineKeyboardButton(m["btn_owner"], url="https://t.me/Tom_2k8"),
            InlineKeyboardButton(m["btn_lang"], callback_data="toggle_lang"),
        ],
        [
            InlineKeyboardButton(
                m["btn_add"], url=f"https://t.me/{BOT_USERNAME}?startgroup=true"
            ),
        ],
        [
            InlineKeyboardButton(m["btn_how"], callback_data="how_to_use"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


# ==========================================================
# ၆။ PRIVATE CHAT (/start)
# ==========================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    name = user.full_name or user.username or ""
    lang = get_user_lang(user.id)
    m = MESSAGES[lang]

    await update.message.reply_photo(
        photo=WELCOME_PHOTO_URL,
        caption=m["welcome"].format(name=name),
        parse_mode="HTML",
        reply_markup=get_main_keyboard(lang),
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = query.from_user
    name = user.full_name or user.username or ""
    lang = get_user_lang(user.id)

    if query.data == "toggle_lang":
        new_lang = "en" if lang == "my" else "my"
        set_user_lang(user.id, new_lang)
        m = MESSAGES[new_lang]

        await query.edit_message_caption(
            caption=m["welcome"].format(name=name),
            parse_mode="HTML",
            reply_markup=get_main_keyboard(new_lang),
        )
        await query.message.reply_text(m["lang_changed"])

    elif query.data == "how_to_use":
        m = MESSAGES[lang]
        await query.message.reply_text(m["how_to_use"], parse_mode="HTML")


# ==========================================================
# ၇။ GROUP WELCOME MESSAGE
# ==========================================================
async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    result = update.chat_member
    if result is None:
        return

    new_member = result.new_chat_member
    old_member = result.old_chat_member

    if new_member.status in ("member", "administrator") and old_member.status in (
        "left",
        "kicked",
        "restricted",
    ):
        name = new_member.user.full_name or new_member.user.username or ""
        group_name = result.chat.title or ""
        try:
            await context.bot.send_message(
                chat_id=result.chat.id,
                text=f"{group_name} မှ ကြိုဆိုပါတယ်ရှင့် {name}",
            )
        except Exception as e:
            logger.error(f"Welcome message ပို့မရ: {e}")


# ==========================================================
# ၈။ SPAM PROTECTION
# ==========================================================
URL_PATTERN = re.compile(
    r"(https?://\S+|www\.\S+|t\.me/\S+)", re.IGNORECASE
)
USERNAME_PATTERN = re.compile(r"(?<!\w)@[A-Za-z0-9_]{4,}")


async def spam_protection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    msg = update.message

    try:
        member = await context.bot.get_chat_member(
            chat_id=update.effective_chat.id, user_id=update.effective_user.id
        )
        if member.status in ("administrator", "creator"):
            return
    except Exception:
        pass

    is_spam = False

    if msg.forward_origin is not None:
        is_spam = True

    text = msg.text or msg.caption or ""
    if URL_PATTERN.search(text):
        is_spam = True

    if USERNAME_PATTERN.search(text):
        is_spam = True

    if is_spam:
        try:
            await msg.delete()
            logger.info(f"Spam ဖျက်လိုက်သည်: {text[:50]}")
        except Exception as e:
            logger.error(f"Spam ဖျက်မရ (Bot ကို Admin ပေးထားပါ): {e}")


# ==========================================================
# ၉။ GROUP AUTO REPLY MEMORY
# ==========================================================
async def group_memory_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    text = update.message.text.strip()

    if update.effective_user.is_bot:
        return

    last = get_last_message(chat_id)
    if last:
        last_user_id, last_text = last
        if last_user_id != user_id and last_text != text:
            save_group_memory(chat_id, last_text, text)

    set_last_message(chat_id, user_id, text)

    reply = get_group_reply(chat_id, text)
    if reply:
        try:
            await update.message.reply_text(reply)
        except Exception as e:
            logger.error(f"Memory reply ပို့မရ: {e}")


# ==========================================================
# ၁၀။ BOT RUN
# ==========================================================
def run_bot():
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(
        CommandHandler("start", start_command, filters=filters.ChatType.PRIVATE)
    )
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(
        ChatMemberHandler(welcome_new_member, ChatMemberHandler.CHAT_MEMBER)
    )

    application.add_handler(
        MessageHandler(
            filters.ChatType.GROUPS & ~filters.COMMAND,
            spam_protection,
        ),
        group=1,
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.ChatType.GROUPS,
            group_memory_handler,
        ),
        group=2,
    )

    logger.info("Bot စတင်နေပါပြီ...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    init_db()
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()

    port = int(os.environ.get("PORT", 5000))
    flask_app.run(host="0.0.0.0", port=port)
