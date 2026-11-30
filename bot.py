import os, threading, urllib.parse, telebot
from flask import Flask, request, render_template_string
from telebot import types

TOKEN = os.environ.get("TOKEN", "")
WEB_URL = "https://" + "://onrender.com"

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
        ("📘 Python asoslari (UZ)", "https://" + "bilimlar.uz/wp-content/uploads/2021/02/k100001.pdf", "py"),
        ("📗 Python dasturlash (UZ)", "https://" + "lib.utu-ranch.uz/media/files/2024/08/21/PYTHON_TILIDA_DASTURLASH_ASOSLARI.pdf", "py"),
        ("📙 Algoritmlar va Python (UZ)", "https://" + "tami.uz/kitob/Python_dasturlash_tili.pdf", "cpp")
    ],
    "ru": [
        ("📘 Погружение в Python 3 (RU)", "https://" + "diveintopython3.net/d/dive-into-python3-ru.pdf", "py"),
        ("🐙 Pro Git (RU)", "https://" + "://git-scm.com", "git")
    ],
    "en": [
        ("📘 Think Python 2e (EN)", "https://" + "://greenteapress.com", "py"),
        ("📙 Eloquent JavaScript (EN)", "https://" + "eloquentjavascript.net/Eloquent_JavaScript.pdf", "web")
    ]
}

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font-family:sans-serif;background:#0f172a;color:#fff;padding:14px;margin:0}
.card{background:#1e293b;border-radius:14px;padding:14px;margin-bottom:12px}
.row{display:flex;gap:8px;margin-bottom:10px}
.btn{flex:1;padding:10px;border:none;border-radius:10px;background:#334155;color:#fff;font-size:14px;cursor:pointer}
.btn.act{background:#0284c7;font-weight:bold}
.bk{display:block;width:100%;text-align:left;padding:12px;margin:6px 0;background:#334155;color:#fff;border:none;border-radius:10px;font-size:15px}
.opt{display:block;width:100%;text-align:left;padding:12px;margin:8px 0;background:#334155;color:#fff;border:none;border-radius:10px;font-size:16px}
.ok{background:#16a34a!important}.no{background:#dc2626!important}
.code{background:#0f172a;padding:10px;border-radius:8px;font-family:monospace;color:#38bdf8;margin:10px 0;font-size:16px}
</style></head><body>
<div class="card">
  <div class="row">
    <button class="btn" id="l_uz" onclick="setL('uz')">🇺🇿 O'zbek</button>
    <button class="btn" id="l_ru" onclick="setL('ru')">🇷🇺 Русский</button>
    <button class="btn" id="l_en" onclick="setL('en')">🇬🇧 English</button>
  </div>
  <div id="menu"></div>
</div>
<div class="card" id="hdr" style="display:none">
  <h3 id="bname" style="margin:0 0 8px 0;color:#38bdf8"></h3>
  <div id="sc" style="font-size:16px;font-weight:bold">✅ 0 | ❌ 0</div>
</div>
<div id="qz"></div>
<script>
const LIST={
  uz:[{t:"📘 Python asoslari (UZ)",k:"py"},{t:"📗 Python dasturlash (UZ)",k:"py"},{t:"📙 Algoritmlar va Python (UZ)",k:"cpp"}],
  ru:[{t:"📘 Погружение в Python 3 (RU)",k:"py"},{t:"🐙 Pro Git (RU)",k:"git"}],
  en:[{t:"📘 Think Python 2e (EN)",k:"py"},{t:"📙 Eloquent JavaScript (EN)",k:"web"}]
};
const STATIC={
  py:[
    {q:{uz:"List (ro'yxat) qaysi qavs bilan yoziladi?",ru:"Какие скобки у списка (list)?",en:"Brackets for list?"},o:["{}","()","[]"],a:2},
    {q:{uz:"Funksiya ochish kalit so'zi?",ru:"Ключевое слово функции?",en:"Keyword to define function?"},o:["def","func","void"],a:0},
    {q:{uz:"Matn uzunligini o'lchovchi funksiya?",ru:"Функция длины строки?",en:"String length function?"},o:["size()","len()","count()"],a:1}
  ],
  web:[
    {q:{uz:"O'zgarmas e'lon qilish?",ru:"Объявление константы?",en:"Declare constant?"},o:["var","let","const"],a:2},
    {q:{uz:"CSS matn rangi xossasi?",ru:"Цвет текста в CSS?",en:"CSS text color?"},o:["font-color","color","bg"],a:1},
    {q:{uz:"ID bo'yicha olish?",ru:"Поиск по ID?",en:"Select by ID?"},o:["getElementById()","getId()","find()"],a:0}
  ],
  cpp:[
    {q:{uz:"Butun son turi?",ru:"Целый тип данных?",en:"Integer type?"},o:["int","str","float"],a:0},
    {q:{uz:"Ekranga chiqarish operatori?",ru:"Оператор вывода?",en:"Output operator?"},o:["cin","cout","print"],a:1},
    {q:{uz:"Qator oxiri belgisi?",ru:"Символ конца строки?",en:"End of statement?"},o:[":",";","."],a:1}
  ],
  git:[
    {q:{uz:"Serverga yuklash?",ru:"Отправить на сервер?",en:"Upload to remote?"},o:["git push","git pull","git add"],a:0},
    {q:{uz:"Yangi repozitoriy ochish?",ru:"Создать репозиторий?",en:"Init repository?"},o:["git start","git init","git new"],a:1},
    {q:{uz:"Holatni tekshirish?",ru:"Проверить статус?",en:"Check status?"},o:["git info","git status","git log"],a:1}
  ]
};
let curL="{{lang}}"||"uz",curT="py",okC=0,noC=0,qNum=0;
function rnd(min,max){return Math.floor(Math.random()*(max-min+1))+min;}
function shuffle(arr){return arr.sort(()=>Math.random()-0.5);}

function makeQ(){
  qNum++;
  const a=rnd(6,49),b=rnd(2,9);
  const ask={uz:"Natijani toping:",ru:"Найдите результат:",en:"Find the output:"}[curL];
  if(Math.random()<0.65){
    let code="",ans="",w=[];
    if(curT==="py"){
      if(Math.random()<0.5){code=`print(${a} // ${b})`;ans=String(Math.floor(a/b));w=[String(a%b),String(Math.floor(a/b)+1),String(a+b)];}
      else{code=`print(${a} % ${b})`;ans=String(a%b);w=[String(Math.floor(a/b)),String((a%b)+1),String(a-b)];}
    }else if(curT==="web"){
      code=`console.log(${a} + ${b})`;ans=String(a+b);w=[`${a}${b}`,String(a*b),String(Math.abs(a-b))];
    }else if(curT==="cpp"){
      code=`cout << ${a} % ${b};`;ans=String(a%b);w=[String(Math.floor(a/b)),String((a%b)+2),String(a-b)];
    }else{
      const pool=STATIC.git;const it=pool[rnd(0,pool.length-1)];
      return {q:it.q[curL]||it.q.uz,code:"",o:it.o,a:it.a};
    }
    const opts=shuffle([ans,w.at(0),w.at(1)]);
    return {q:ask,code:code,o:opts,a:opts.indexOf(ans)};
  }else{
    const pool=STATIC[curT]||STATIC.py;
    const it=pool[rnd(0,pool.length-1)];
    return {q:it.q[curL]||it.q.uz,code:"",o:it.o,a:it.a};
  }
}

function nextQ(){
  const item=makeQ();
  const box=document.getElementById("qz");box.innerHTML="";
  const card=document.createElement("div");card.className="card";
  card.innerHTML=`<div style="font-size:17px;font-weight:bold">#${qNum}. ${item.q}</div>`+(item.code?`<div class="code">${item.code}</div>`:"");
  item.o.forEach((op,oi)=>{
    const bt=document.createElement("button");bt.className="opt";bt.textContent=op;
    bt.onclick=()=>{
      if(card.dataset.d)return;card.dataset.d="1";
      if(oi===item.a){bt.classList.add("ok");okC++;}
      else{bt.classList.add("no");card.querySelectorAll(".opt").item(item.a).classList.add("ok");noC++;}
      document.getElementById("sc").textContent=`✅ ${okC} | ❌ ${noC}`;
      setTimeout(nextQ,750);
    };
    card.appendChild(bt);
  });
  box.appendChild(card);
}

function setL(l){
  curL=l;
  ["uz","ru","en"].forEach(x=>document.getElementById("l_"+x).classList.toggle("act",x===l));
  const m=document.getElementById("menu");m.innerHTML="";
  (LIST[l]||LIST.uz).forEach(b=>{
    const bt=document.createElement("button");bt.className="bk";bt.textContent=b.t;
    bt.onclick=()=>startQ(b.t,b.k);m.appendChild(bt);
  });
}

function startQ(title,topic){
  curT=topic||"py";okC=0;noC=0;qNum=0;
  document.getElementById("hdr").style.display="block";
  document.getElementById("bname").textContent=title;
  document.getElementById("sc").textContent="✅ 0 | ❌ 0";
  nextQ();
}
setL(curL);
const initB="{{book}}";const initT="{{topic}}";
if(initB)startQ(initB,initT||"py");
</script></body></html>"""

@app.route('/')
def home():
    return "Bot 24/7 ishlamoqda!"

@app.route('/quiz')
def quiz_page():
    return render_template_string(HTML, book=request.args.get("book", ""), topic=request.args.get("topic", "py"), lang=request.args.get("lang", "uz"))

@bot.message_handler(commands=['start'])
def start(m):
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang:uz"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang:ru"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang:en")
    )
    bot.send_message(m.chat.id, "🇺🇿 Tilni tanlang:\n🇷🇺 Выберите язык:\n🇬🇧 Choose language:", reply_markup=kb)

def q_url(title, lang, topic):
    return f"{WEB_URL}/quiz?{urllib.parse.urlencode({'book': title, 'lang': lang, 'topic': topic})}"

def show_books(cid, lang):
    rkb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    rkb.add(types.KeyboardButton(UI[lang]["lang"]))
    bot.send_message(cid, UI[lang]["choose"], reply_markup=rkb)
    for i, (title, url, topic) in enumerate(BOOKS[lang]):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(UI[lang]["pdf"], callback_data=f"pdf:{lang}:{i}"))
        kb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(q_url(title, lang, topic))))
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
title, url, topic = BOOKS.get(lang)[int(idx_str)]
bot.answer_callback_query(c.id)
wm = bot.send_message(c.message.chat.id, UI[lang]["wait"])
qkb = types.InlineKeyboardMarkup()
qkb.add(types.InlineKeyboardButton(UI[lang]["quiz"], web_app=types.WebAppInfo(q_url(title, lang, topic))))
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
app.run(host="0.0.0.0", port=port
