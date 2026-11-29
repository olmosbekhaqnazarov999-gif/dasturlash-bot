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
    "uz": {
        "choose": "📚 O'zbek tilidagi PDF kitobni tanlang:",
        "pdf": "📥 PDF kitobni yuklash",
        "quiz": "🧠 O'qib bo'ldim — Test ishlash",
        "wait": "⏳ PDF kitob yuklanmoqda...",
        "link": "📥 Fayl hajmi katta, havola orqali yuklang:",
        "lang": "🌐 Tilni o'zgartirish"
    },
    "ru": {
        "choose": "📚 Выберите русскую PDF книгу:",
        "pdf": "📥 Скачать PDF книгу",
        "quiz": "🧠 Прочитал — Пройти тест",
        "wait": "⏳ PDF книга загружается...",
        "link": "📥 Файл большой, скачайте по ссылке:",
        "lang": "🌐 Сменить язык"
    },
    "en": {
        "choose": "📚 Choose an English PDF book:",
        "pdf": "📥 Download PDF Book",
        "quiz": "🧠 Done Reading — Take Test",
        "wait": "⏳ Uploading PDF book...",
        "link": "📥 File is large, download via link:",
        "lang": "🌐 Change Language"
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

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Test</title>
<script src="https://telegram.org"></script>
<style>
  body { font-family: sans-serif; background: #0f172a; color: #f8fafc; padding: 16px; margin: 0; }
  .card { background: #1e293b; border-radius: 14px; padding: 16px; margin-bottom: 14px; box-shadow: 0 4px 12px rgba(0,0,0,0.3); }
  h2 { font-size: 18px; color: #38bdf8; margin-top: 0; }
  .q { font-size: 16px; font-weight: bold; margin-bottom: 12px; }
  .opt { display: block; width: 100%; text-align: left; padding: 12px; margin: 8px 0; background: #334155; color: #fff; border: none; border-radius: 10px; font-size: 15px; cursor: pointer; }
  .opt.ok { background: #16a34a !important; }
  .opt.no { background: #dc2626 !important; }
  .res { text-align: center; font-size: 20px; font-weight: bold; color: #4ade80; display: none; }
</style>
</head>
<body>
  <div class="card">
    <h2>📖 {{ book }}</h2>
    <div id="score">0 / 5</div>
  </div>
  <div id="quiz"></div>
  <div class="card res" id="done"></div>
<script>
  const tg = window.Telegram.WebApp;
  tg.expand();
  const topic = "{{ topic }}";
  const lang = "{{ lang }}";
  const DB = {
    py: {
      uz: [
        {q: "Python'da ekranga matn chiqarish funksiyasi?", o: ["print()", "echo()", "console.log()", "printf()"], a: 0},
        {q: "17 // 5 amali natijasi nechaga teng?", o: ["3.4", "3", "2", "12"], a: 1},
        {q: "Ro'yxat (list) qaysi qavs bilan yoziladi?", o: ["{}", "()", "[]", "<>"], a: 2},
        {q: "Funksiya e'lon qilish kalit so'zi?", o: ["func", "function", "def", "void"], a: 2},
        {q: "Matn uzunligini o'lchovchi funksiya?", o: ["size()", "count()", "length()", "len()"], a: 3}
      ],
      ru: [
        {q: "Функция вывода текста в Python?", o: ["print()", "echo()", "write()", "out()"], a: 0},
        {q: "Чему равно 17 // 5 в Python?", o: ["3.4", "3", "2", "12"], a: 1},
        {q: "Какие скобки используются для списка (list)?", o: ["{}", "()", "[]", "<>"], a: 2},
        {q: "Ключевое слово для создания функции?", o: ["func", "def", "function", "void"], a: 1},
        {q: "Функция для определения длины строки?", o: ["size()", "count()", "len()", "length()"], a: 2}
      ],
      en: [
        {q: "Which function prints output in Python?", o: ["print()", "echo()", "log()", "write()"], a: 0},
        {q: "What is 17 // 5 in Python?", o: ["3.4", "3", "2", "12"], a: 1},
        {q: "Which brackets define a list in Python?", o: ["{}", "()", "[]", "<>"], a: 2},
        {q: "Keyword to define a function in Python?", o: ["func", "def", "function", "void"], a: 1},
        {q: "Function to get length of a string?", o: ["size()", "count()", "len()", "length()"], a: 2}
      ]
    },
    web: {
      uz: [
        {q: "JavaScript'da o'zgarmas e'lon qilish?", o: ["var", "let", "const", "int"], a: 2},
        {q: "'5' + 2 natijasi JS'da nima bo'ladi?", o: ["7", "'52'", "Xato", "10"], a: 1},
        {q: "HTML sahifa sarlavhasi tegi?", o: ["<head>", "<title>", "<h1>", "<meta>"], a: 1},
        {q: "CSS'da matn rangini o'zgartirish?", o: ["font-color", "text-color", "color", "bg"], a: 2},
        {q: "DOM elementini ID bo'yicha olish?", o: ["getElementById()", "queryId()", "getId()", "find()"], a: 0}
      ],
      ru: [
        {q: "Объявление константы в JavaScript?", o: ["var", "let", "const", "int"], a: 2},
        {q: "Результат '5' + 2 в JS?", o: ["7", "'52'", "Ошибка", "10"], a: 1},
        {q: "Тег заголовка вкладки в HTML?", o: ["<head>", "<title>", "<h1>", "<meta>"], a: 1},
        {q: "Свойство цвета текста в CSS?", o: ["font-color", "text-color", "color", "bg"], a: 2},
        {q: "Поиск элемента по ID в DOM?", o: ["getElementById()", "queryId()", "getId()", "find()"], a: 0}
      ],
      en: [
        {q: "How to declare a constant in JS?", o: ["var", "let", "const", "int"], a: 2},
        {q: "What is '5' + 2 in JavaScript?", o: ["7", "'52'", "Error", "10"], a: 1},
        {q: "HTML tag for page title?", o: ["<head>", "<title>", "<h1>", "<meta>"], a: 1},
        {q: "CSS property for text color?", o: ["font-color", "text-color", "color", "bg"], a: 2},
        {q: "Select DOM element by ID?", o: ["getElementById()", "queryId()", "getId()", "find()"], a: 0}
      ]
    }
  };
  const questions = (DB[topic] && DB[topic][lang]) ? DB[topic][lang] : DB.py[lang] || DB.py.uz;
  let score = 0, answered = 0;
  const box = document.getElementById("quiz");
  questions.forEach((item, qi) => {
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `<div class="q">${qi + 1}. ${item.q}</div>`;
    item.o.forEach((opt, oi) => {
      const btn = document.createElement("button");
      btn.className = "opt";
      btn.textContent = opt;
      btn.onclick = () => {
        if (card.dataset.done) return;
        card.dataset.done = "1";
        answered++;
        if (oi === item.a) { btn.classList.add("ok"); score++; }
        else { btn.classList.add("no"); card.querySelectorAll(".opt").item(item.a).classList.add("ok"); }
        document.getElementById("score").textContent = `${score} / ${questions.length}`;
        if (answered === questions.length) {
          const d = document.getElementById("done");
          d.style.display = "block";
          d.textContent = `🎉 ${score} / ${questions.length}`;
        }
      };
      card.appendChild(btn);
    });
    box.appendChild(card);
  });
</script>
</body>
</html>"""

@app.route('/')
def home():
    return "Bot 24/7 ishlamoqda!"

@app.route('/quiz')
def quiz_page():
    book = request.args.get("book", "Kitob")
    topic = request.args.get("topic", "py")
    lang = request.args.get("lang", "uz")
    return render_template_string(HTML_PAGE, book=book, topic=topic, lang=lang)

@bot.message_handler(commands=['start'])
def start(m):
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang:uz"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang:ru"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang:en")
    )
    bot.send_message(m.chat.id, "🇺🇿 Tilni tanlang:\n🇷🇺 Выберите язык:\n🇬🇧 Choose language:", reply_markup=kb)

def make_quiz_url(title, topic, lang):
    q = urllib.parse.urlencode({"book": title, "topic": topic, "lang": lang})
    return f"{WEB_URL}/quiz?{q}"

def show_books(cid, lang):
    rkb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    rkb.add(types.KeyboardButton(UI[lang]["lang"]))
    bot.send_message(cid, UI[lang]["choose"], reply_markup=rkb)
    for i, (title, url, topic) in enumerate(BOOKS[lang]):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(UI[lang]["pdf"], callback_data=f"pdf:{lang}:{i}"))
        kb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(make_quiz_url(title, topic, lang))))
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
            )
    bot.send_message(m.chat.id, "🇺🇿 Tilni tanlang:\n🇷🇺 Выберите язык:\n🇬🇧 Choose language:", reply_markup=kb)

def make_quiz_url(title, topic, lang):
    q = urllib.parse.urlencode({"book": title, "topic": topic, "lang": lang})
    return f"{WEB_URL}/quiz?{q}"

def show_books(cid, lang):
    rkb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    rkb.add(types.KeyboardButton(UI[lang]["lang"]))
    bot.send_message(cid, UI[lang]["choose"], reply_markup=rkb)
    for i, (title, url, topic) in enumerate(BOOKS[lang]):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(UI[lang]["pdf"], callback_data=f"pdf:{lang}:{i}"))
        kb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(make_quiz_url(title, topic, lang))))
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
        books_list = BOOKS.get(lang)
        title, url, topic = books_list[int(idx_str)]
        bot.answer_callback_query(c.id)
        wm = bot.send_message(c.message.chat.id, UI[lang]["wait"])
        qkb = types.InlineKeyboardMarkup()
        qkb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(make_quiz_url(title, topic, lang))))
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

        show_books(c.message.chat.id, lang)
    elif c.data.startswith("pdf:"):
        _, lang, idx_str = c.data.split(":")
        books_list = BOOKS.get(lang)
