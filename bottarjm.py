import telebot
import requests
import os
from flask import Flask, request
from urllib.parse import quote

TOKEN = os.getenv("TOKEN", "").strip()
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

EMAIL = "madjed.biskra@gmail.com"

# 5 سيرفرات تاع ترجمة، إذا واحد حبس يجرب الآخر
LIBRE_URLS = [
    "https://translate.argosopentech.com/translate",
    "https://libretranslate.de/translate",
    "https://translate.terraprint.co/translate",
    "https://libretranslate.com/translate",
    "https://translatium.com/translate",
]

HEADERS = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}

def translate_one(chunk, src, dest):
    # المحاولة 1: نجربو سيرفرات Libre واحد ورا واحد
    for url in LIBRE_URLS:
        try:
            data = requests.post(url, json={"q": chunk, "source": src, "target": dest, "format": "text"}, headers=HEADERS, timeout=15).json()
            if "translatedText" in data and data["translatedText"]:
                print("ترجم بـ:", url)
                return data["translatedText"]
        except Exception as e:
            print("Libre فشل:", url, e)
            continue

    # المحاولة 2: MyMemory بالايميل
    try:
        url = f"https://api.mymemory.translated.net/get?q={quote(chunk)}&langpair={src}|{dest}&de={EMAIL}"
        data = requests.get(url, timeout=15).json()
        t = data['responseData']['translatedText']
        if t and "WARNING" not in t and "YOU USED" not in t:
            print("ترجم بـ MyMemory")
            return t
    except Exception as e:
        print("MyMemory failed:", e)

    return None

def translate(word, src, dest):
    if len(word) > 1000:
        return "النص طويل بزاف، ابعث 1000 حرف برك (حوالي 10 سطور)"

    chunks = []
    current = ""
    for w in word.split(" "):
        if len(current) + len(w) + 1 > 400:
            chunks.append(current)
            current = w
        else:
            current = current + " " + w if current else w
    if current:
        chunks.append(current)

    results = []
    for chunk in chunks:
        res = translate_one(chunk, src, dest)
        if res:
            results.append(res)
        else:
            results.append("[ما قدرتش نترجم هذي القطعة]")

    return " ".join(results)

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        update = telebot.types.Update.de_json(request.get_data().decode('UTF-8'))
        if update.message and update.message.text:
            chat_id = update.message.chat.id
            text = update.message.text.strip()

            if text == "/start":
                bot.send_message(chat_id, "اهلا بيك في Tarjm 👋\nابعثلي أي نص، وانا نترجمو ليك\nعربي -> انجليزي + فرنسي\nانجليزي / فرنسي -> عربي")

            elif any('\u0600' <= c <= '\u06FF' for c in text):
                en = translate(text, "ar", "en")
                fr = translate(text, "ar", "fr")
                bot.send_message(chat_id, f"انجليزي: {en}\nفرنسي: {fr}")

            else:
                ar = translate(text, "en", "ar")
                if ar.lower().strip() == text.lower().strip():
                    ar = translate(text, "fr", "ar")
                bot.send_message(chat_id, f"عربي: {ar}")

    except Exception as e:
        print("WEBHOOK ERROR:", e)
    return "OK", 200

@app.route('/')
def index():
    return "البوت يخدم!"
