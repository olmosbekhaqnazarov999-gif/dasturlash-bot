import os, random, threading, telebot
from flask import Flask
from telebot import types

TOKEN = "9147493797:AAHFfX-DDn7wmHvMs88FdWHT-vo2ubY-s3U"
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot 24/7 ishlamoqda!"

user_lang = {}
sessions = {}
pdf_cache = {}

UI = {
    "uz": {
        "choose": "📚 O'zbek tilidagi PDF kitobni tanlang:",
        "pdf": "📥 O'zbekcha PDF kitobni yuklash",
        "quiz": "🧠 Test ishlash",
        "wait": "⏳ Yuklanmoqda...",
        "link": "📥 Fayl hajmi katta, havola orqali yuklang:",
        "lang": "🌐 Tilni o'zgartirish",
        "other": "📚 Boshqa kitob",
        "ok": "✅ To'g'ri!",
        "no": "❌ Xato!",
        "hdr": "📝 *Test*"
    },
    "ru": {
        "choose": "📚 Выберите русскую PDF книгу:",
        "pdf": "📥 Скачать русскую PDF книгу",
        "quiz": "🧠 Пройти тест",
        "wait": "⏳ Загрузка...",
        "link": "📥 Файл большой, скачайте по ссылке:",
        "lang": "🌐 Сменить язык",
        "other": "📚 Другая книга",
        "ok": "✅ Верно!",
        "no": "❌ Ошибка!",
        "hdr": "📝 *Тест*"
    },
    "en": {
        "choose": "📚 Choose an English PDF book:",
        "pdf": "📥 Download English PDF Book",
        "quiz": "🧠 Take Test",
        "wait": "⏳ Loading...",
        "link": "📥 File is large, download via link:",
        "lang": "🌐 Change Language",
        "other": "📚 Another Book",
        "ok": "✅ Correct!",
        "no": "❌ Wrong!",
        "hdr": "📝 *Test*"
    }
}

BOOKS = {
    "uz": [
        ("📘 Python asoslari (O'zbekcha PDF)", "https://bilimlar.uz", "py"),
        ("📗 Python dasturlash (SamDU O'zbekcha PDF)", "https://utu-ranch.uz", "py"),
        ("📙 Algoritmlar va Python (O'zbekcha PDF)", "https://tami.uz", "cpp")
    ],
    "ru": [
        ("📘 Погружение в Python 3 (Русский PDF)", "https://diveintopython3.net", "py"),
        ("🐙 Pro Git (Русское издание PDF)", "https://git-scm.com", "git")
    ],
    "en": [
        ("📘 Think Python 2e (English PDF)", "https://greenteapress.com", "py"),
        ("📙 Eloquent JavaScript (English PDF)", "https://eloquentjavascript.net", "web"),
        ("📕 Think C++ (English PDF)", "https://greenteapress.com", "cpp"),
        ("☕ Think Java (English PDF)", "https://greenteapress.com", "java")
    ]
}

def make_q(topic, lang):
    a, b = random.randint(5, 45), random.randint(2, 9)
    t = {"uz": "Natijani toping:", "ru": "Найдите результат:", "en": "Find the output:"}[lang]
    if topic == "py":
        q, ans, w = f"🐍 Python — {t}\n`print({a} // {b})`", str(a // b), [str(a % b), str(a // b + 1), str(a + b)]
    elif topic == "web":
        q, ans, w = f"🌐 Web (JS) — {t}\n`console.log({a} + {b})`", str(a + b), [f"{a}{b}", str(a * b), str(abs(a - b))]
    elif topic == "cpp":
        q, ans, w = f"⚙️ C++ — {t}\n`cout << {a} % {b};`", str(a % b), [str(a // b), str(a % b + 1), str(a - b)]
    elif topic == "java":
        q, ans, w = f"☕ Java — {t}\n`System.out.println({a} * {b});`", str(a * b), [str(a + b), str(a * b + 3), str(a - b)]
    else:
        gq = {"uz": "🐙 Git: Serverga yuklash buyrug'i?", "ru": "🐙 Git: Команда отправки на сервер?", "en": "🐙 Git: Upload command?"}[lang]
        q, ans, w = gq, "git push", ["git pull", "git init", "git add"]
    opts = [ans] + w
    random.shuffle(opts)
    return {"q": q, "opts": opts, "ans": opts.index(ans)}

@bot.message_handler(commands=['start'])
def start(m):
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang:uz"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang:ru"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang:en")
    )
    bot.send_message(m.chat.id, "🇺🇿 Tilni tanlang:\n🇷🇺 Выберите язык:\n🇬🇧 Choose language:", reply_markup=kb)

def show_books(cid, lang):
    rkb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    rkb.add(types.KeyboardButton(UI[lang]["lang"]))
    bot.send_message(cid, UI[lang]["choose"], reply_markup=rkb)
    for i, (title, url, topic) in enumerate(BOOKS[lang]):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(UI[lang]["pdf"], callback_data=f"pdf:{lang}:{i}"))
        kb.add(types.InlineKeyboardButton(UI[lang]["quiz"], callback_data=f"t:{topic}"))
        bot.send_message(cid, f"*{title}*", parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(content_types=['text'])
def on_text(m):
    lang = user_lang.get(m.from_user.id, "uz")
    if m.text == UI[lang]["lang"]:
        start(m)
    else:
        show_books(m.chat.id, lang)

def send_q(cid, uid, mid=None):
    s = sessions[uid]
    lang = user_lang.get(uid, "uz")
    q = make_q(s["topic"], lang)
    s["q"] = q
    txt = f"{UI[lang]['hdr']} | ✅ {s['ok']} | ❌ {s['no']}\n\n{q['q']}"
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(*[types.InlineKeyboardButton(o, callback_data=f"a:{i}") for i, o in enumerate(q["opts"])])
    kb.add(types.InlineKeyboardButton(UI[lang]["other"], callback_data="stop"))
    if mid:
        bot.edit_message_text(txt, cid, mid, parse_mode="Markdown", reply_markup=kb)
    else:
        bot.send_message(cid, txt, parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid = c.from_user.id
    if c.data.startswith("lang:"):
        parts = c.data.split(":")
        lang = parts[1]
        user_lang[uid] = lang
        bot.answer_callback_query(c.id)
        show_books(c.message.chat.id, lang)
    elif c.data.startswith("pdf:"):
        parts = c.data.split(":")
        lang, idx = parts[1], int(parts[2])
        title, url, topic = BOOKS[lang][idx]
        bot.answer_callback_query(c.id)
        wm = bot.send_message(c.message.chat.id, UI[lang]["wait"])
        qkb = types.InlineKeyboardMarkup()
        qkb.add(types.InlineKeyboardButton(UI[lang]["quiz"], callback_data=f"t:{topic}"))
        try:
            if url in pdf_cache:
                bot.send_document(c.message.chat.id, pdf_cache[url], caption=title, reply_markup=qkb)
            else:
                sent = bot.send_document(c.message.chat.id, url, caption=title, reply_markup=qkb)
                pdf_cache[url] = sent.document.file_id
            bot.delete_message(c.message.chat.id, wm.message_id)
        except Exception:
            bot.edit_message_text(f"{UI[lang]['link']}\n{url}", c.message.chat.id, wm.message_id, reply_markup=qkb)
    elif c.data.startswith("t:"):
        parts = c.data.split(":")
        bot.answer_callback_query(c.id)
        sessions[uid] = {"topic": parts[1], "ok": 0, "no": 0}
        send_q(c.message.chat.id, uid)
    elif c.data == "stop":
        bot.answer_callback_query(c.id)
        show_books(c.message.chat.id, user_lang.get(uid, "uz"))
    elif c.data.startswith("a:"):
        s = sessions.get(uid)
        lang = user_lang.get(uid, "uz")
        if not s:
            return
        parts = c.data.split(":")
        if int(parts[1]) == s["q"]["ans"]:
            s["ok"] += 1
            bot.answer_callback_query(c.id, UI[lang]["ok"])
        else:
            s["no"] += 1
            bot.answer_callback_query(c.id, UI[lang]["no"])
        send_q(c.message.chat.id, uid, c.message.message_id)

def run_bot():
    bot.polling(none_stop=True, interval=1)

if __name__ == "__main__":
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
