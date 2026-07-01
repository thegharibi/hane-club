# ----------------------------------------------------------
#  اینجا توکن را قرار بده ↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓
TOKEN = "8670953653:AAH6fPpf_GZ-JV989Sh7kcbzXbSo-cfBrq0"
# ----------------------------------------------------------

import telebot
from telebot import types
import sqlite3
import random

bot = telebot.TeleBot(TOKEN)

# ---------------- DATABASE ---------------- #

conn = sqlite3.connect("instagram_bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    display_name TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS posts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    type TEXT,
    file_id TEXT,
    caption TEXT,
    likes INTEGER DEFAULT 0
)
""")

conn.commit()

# ---------------- START ---------------- #

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id

    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    user = cursor.fetchone()

    if not user:
        msg = bot.send_message(message.chat.id, "سلام 👋\nلطفا یک نام نمایشی وارد کن:")
        bot.register_next_step_handler(msg, save_display_name)
    else:
        send_main_menu(message.chat.id)

# ---------------- SAVE NAME ---------------- #

def save_display_name(message):
    user_id = message.from_user.id
    display_name = message.text

    cursor.execute("INSERT OR REPLACE INTO users(user_id, display_name) VALUES(?, ?)", (user_id, display_name))
    conn.commit()

    bot.send_message(message.chat.id, "نام ثبت شد ✅")
    send_main_menu(message.chat.id)

# ---------------- MENU ---------------- #

def send_main_menu(chat_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    markup.add(
        types.KeyboardButton("📌 اکسپلور"),
        types.KeyboardButton("⬆️ اپلود کردن"),
        types.KeyboardButton("❤️ تعداد لایک")
    )

    bot.send_message(chat_id, "یکی از گزینه‌ها را انتخاب کن:", reply_markup=markup)

# ---------------- EXPLORE ---------------- #

@bot.message_handler(func=lambda m: m.text == "📌 اکسپلور")
def explore(message):
    cursor.execute("SELECT * FROM posts ORDER BY likes DESC")
    posts = cursor.fetchall()

    if not posts:
        bot.send_message(message.chat.id, "❌ هنوز پستی وجود ندارد.")
        return

    top_posts = posts[:5]
    random_posts = posts[5:]
    random.shuffle(random_posts)

    final_posts = top_posts + random_posts

    for post in final_posts:

        post_id, user_id, post_type, file_id, caption, likes = post

        cursor.execute("SELECT display_name FROM users WHERE user_id=?", (user_id,))
        user = cursor.fetchone()
        username = user[0] if user else "Unknown"

        markup = types.InlineKeyboardMarkup()
        like_btn = types.InlineKeyboardButton(f"❤️ {likes}", callback_data=f"like_{post_id}")
        markup.add(like_btn)

        text = f"👤 {username}\n\n{caption}"

        if post_type == "photo":
            bot.send_photo(message.chat.id, file_id, caption=text, reply_markup=markup)
        elif post_type == "video":
            bot.send_video(message.chat.id, file_id, caption=text, reply_markup=markup)
        else:
            bot.send_message(message.chat.id, text, reply_markup=markup)

# ---------------- UPLOAD ---------------- #

@bot.message_handler(func=lambda m: m.text == "⬆️ اپلود کردن")
def upload_post(message):
    msg = bot.send_message(message.chat.id, "پست را ارسال کن (متن/عکس/ویدیو)")
    bot.register_next_step_handler(msg, save_post)

def save_post(message):
    user_id = message.from_user.id

    if message.content_type == "text":
        cursor.execute("INSERT INTO posts(user_id, type, file_id, caption) VALUES(?,?,?,?)",
                       (user_id, "text", "", message.text))
        conn.commit()
        bot.send_message(message.chat.id, "پست متنی ذخیره شد.")

    elif message.content_type == "photo":
        file_id = message.photo[-1].file_id
        caption = message.caption or ""
        cursor.execute("INSERT INTO posts(user_id, type, file_id, caption) VALUES(?,?,?,?)",
                       (user_id, "photo", file_id, caption))
        conn.commit()
        bot.send_message(message.chat.id, "عکس اپلود شد.")

    elif message.content_type == "video":
        file_id = message.video.file_id
        caption = message.caption or ""
        cursor.execute("INSERT INTO posts(user_id, type, file_id, caption) VALUES(?,?,?,?)",
                       (user_id, "video", file_id, caption))
        conn.commit()
        bot.send_message(message.chat.id, "ویدیو اپلود شد.")

    else:
        bot.send_message(message.chat.id, "❌ فرمت پشتیبانی نمی‌شود.")

# ---------------- LIKE SYSTEM ---------------- #

@bot.callback_query_handler(func=lambda call: call.data.startswith("like_"))
def like_post(call):
    post_id = int(call.data.split("_")[1])
    cursor.execute("UPDATE posts SET likes = likes + 1 WHERE id=?", (post_id,))
    conn.commit()

    cursor.execute("SELECT likes FROM posts WHERE id=?", (post_id,))
    likes = cursor.fetchone()[0]

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton(f"❤️ {likes}", callback_data=f"like_{post_id}"))

    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=markup)
    bot.answer_callback_query(call.id, "❤️ لایک شد")

# ---------------- MY LIKES ---------------- #

@bot.message_handler(func=lambda m: m.text == "❤️ تعداد لایک")
def my_likes(message):
    user_id = message.from_user.id
    cursor.execute("SELECT SUM(likes) FROM posts WHERE user_id=?", (user_id,))
    total = cursor.fetchone()[0] or 0
    bot.send_message(message.chat.id, f"❤️ مجموع لایک‌های شما: {total}")

# ---------------- RUN ---------------- #

bot.infinity_polling()
