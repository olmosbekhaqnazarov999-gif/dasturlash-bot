import os, threading, urllib.parse, telebot
from flask import Flask, request, render_template_string
from telebot import types

TOKEN = "9147493797:AAHFfX-DDn7wmHvMs88FdWHT-vo2ubY-s3U"
WEB_URL = "https://onrender.com"

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)
user_lang = {}
pdf_cache = {}

UI = {
    "uz": {"choose": "📚 PDF kitobni tanlang:", "pdf": "📥 PDF yuklash", "quiz": "🧠 O'qib bo'ldim — Test ishlash", "wait": "⏳ Yuklanmoqda...", "link": "📥 Havola:", "lang": "🌐 Til"},
    "ru": {"choose": "📚 Выберите PDF книгу:", "pdf": "📥 Скачать PDF", "quiz": "🧠 Прочитал — Пройти тест", "wait": "⏳ Загрузка...", "link": "📥 Ссылка:", "lang": "🌐 Язык"},
    "en": {"choose": "📚 Choose a PDF book:", "pdf": "📥 Download PDF", "quiz": "🧠 Done Reading — Take Test", "wait": "⏳ Loading...", "link": "📥 Link:", "lang": "🌐 Language"}
}

BOOKS = {
    "uz": [
        ("📘 Python asoslari (UZ)", "https://bilimlar.uz", "py"),
        ("📗 Python dasturlash (UZ)", "https://utu-ranch.uz", "py"),
        ("📙 Algoritmlar va Python (UZ)", "https://tami.uz", "cpp")
    ],
    "ru": [
        ("📘 Погружение в Python 3 (RU)", "https://diveintopython3.net", "py"),
        ("🐙 Pro Git (RU)", "https://git-scm.com", "git")
    ],
    "en": [
        ("📘 Think Python 2e (EN)", "https://greenteapress.com", "py"),
        ("📙 Eloquent JavaScript (EN)", "https://eloquentjavascript.net", "web")
    ]
}

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://telegram.org"></script>
<style>body{font-family:sans-serif;background:#0f172a;color:#fff;padding:16px}.card{background:#1e293b;border-radius:12px;padding:16px;margin-bottom:12px}
.opt{display:block;width:100%;text-align:left;padding:12px;margin:8px 0;background:#334155;color:#fff;border:none;border-radius:8px;font-size:15px}
.ok{background:#16a34a!important}.no{background:#dc2626!important}</style></head><body>
<div class="card"><h3>📖 {{book}}</h3><div id="sc">0 / 3</div></div><div id="qz"></div>
<script>
const tg=window.Telegram.WebApp;tg.expand();
const DB={
uz:[{q:"print(17 // 5) natijasi?",o:["3.4","3","2"],a:1},{q:"List qavsi?",o:["{}","()","[]"],a:2},{q:"Funksiya kalit so'zi?",o:["def","func","void"],a:0}],
ru:[{q:"Результат print(17 // 5)?",o:["3.4","3","2"],a:1},{q:"Скобки списка?",o:["{}","()","[]"],a:2},{q:"Создание функции?",o:["def","func","void"],a:0}],
en:[{q:"Output of print(17 // 5)?",o:["3.4","3","2"],a:1},{q:"List brackets?",o:["{}","()","[]"],a:2},{q:"Define function?",o:["def","func","void"],a:0}]
};
const qs=DB["{{lang}}"]||DB.uz;let s=0;const b=document.getElementById("qz");
qs.forEach((it,i)=>{const c=document.createElement("div");c.className="card";c.innerHTML=`<b>${i+1}. ${it.q}</b>`;
it.o.forEach((op,oi)=>{const bt=document.createElement("button");bt.className="opt";bt.textContent=op;
bt.onclick=()=>{if(c.dataset.d)return;c.dataset.d="1";if(oi===it.a){bt.classList.add("ok");s++}else{bt.classList.add("no");c.querySelectorAll(".opt").item(it.a).classList.add("ok")}
document.getElementById("sc").textContent=`${s} / ${qs.length}`};c.appendChild(bt)});b.appendChild(c)});
</script></body></html>"""

@app.route('/')
def home():
    return "Bot 24/7 ishlamoqda!"

@app.route('/quiz')
def quiz_page():
    return render_template_string(HTML, book=request.args.get("book", "Kitob"), lang=request.args.get("lang", "uz"))

@bot.message_handler(commands=['start'])
def start(m):
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang:uz"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang:ru"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang:en")
    )
    bot.send_message(m.chat.id, "🇺🇿 Tilni tanlang:\n🇷🇺 Выберите язык:\n🇬🇧 Choose language:", reply_markup=kb)

def q_url(title, lang):
    return f"{WEB_URL}/quiz?{urllib.parse.urlencode({'book': title, 'lang': lang})}"

def show_books(cid, lang):
    rkb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    rkb.add(types.KeyboardButton(UI[lang]["lang"]))
    bot.send_message(cid, UI[lang]["choose"], reply_markup=rkb)
    for i, (title, url, _) in enumerate(BOOKS[lang]):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(UI[lang]["pdf"], callback_data=f"pdf:{lang}:{i}"))
        kb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(q_url(title, lang))))
        bot.send_message(cid, f"*{title}*", parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(content_types=['text'])
def on_text(m):
    lang = user_lang.get(m.from_user.id, "uz")
    if m.text == UI[lang]["lang"]:
        start(m)
    else:
        show_books(m.chat.id, lang)

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid = c.from_user.id
    if c.data.startswith("lang:"):
        _, lang = c.data.split(":")
        user_lang[uid] = lang
        bot.answer_callback_query(c.id)
        show_books(c.message.chat.id, lang)
    elif c.data.startswith("pdf:"):
        _, lang, idx_str = c.data.split(":")
        title, url, _ = BOOKS.get(lang)[int(idx_str)]
        bot.answer_callback_query(c.id)
        wm = bot.send_message(c.message.chat.id, UI[lang]["wait"])
        qkb = types.InlineKeyboardMarkup()
        qkb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(q_url(title, lang))))
        try:
            if url in pdf_cache:
                bot.send_document(c.message.chat.id, pdf_cache[url], caption=title, reply_markup=qkb)
            else:
                sent = bot.send_document(c.message.chat.id, url, caption=title, reply_markup=qkb)
                pdf_cache[url] = sent.document.file_id
            bot.delete_message(c.message.chat.id, wm.message_id)
        except Exception:
            bot.edit_message_text(f"{UI[lang]['link']}\n{url}", c.message.chat.id, wm.message_id, reply_markup=qkb)

def run_bot():
    bot.polling(none_stop=True, interval=1)

threading.Thread(target=run_bot).start()
port = int(os.environ.get("PORT", 10000))
app.run(host="0.0.0.0", port=port)
