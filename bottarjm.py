import telebot
import requests
import os
from flask import Flask, request
from deep_translator import GoogleTranslator, MyMemoryTranslator

TOKEN = os.getenv("TOKEN", "").strip()
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

EMAIL = "madjed.biskra@gmail.com"

def translate(word, src, dest):
    if len(word) > 1000:
        return "النص طويل بزاف، ابعث 1000 حرف برك"

    # المحاولة 1: deep-translator بـ Google
    try:
        result = GoogleTranslator(source=src, target=dest).translate(word)
        if result and "WARNING" not in result:
            print("ترجم بـ deep-translator Google")
            return result
    except Exception as e:
        print("deep Google فشل:", e)

    # المحاولة 2: deep-translator بـ MyMemory
    try:
        result = MyMemoryTranslator(source=src, target=dest, email=EMAIL).translate(word)
        if result and "WARNING" not in result and "YOU USED" not in result:
            print("ترجم بـ deep-translator MyMemory")
            return result
    except Exception as e:
        print("deep MyMemory فشل:", e)

    # المحاولة 3: MyMemory مباشرة عبر Proxy
    try:
        from urllib.parse import quote
        mymemory_url = f"https://api.mymemory.translated.net/get?q={quote(word)}&langpair={src}|{dest}&de={EMAIL}"
        proxy_url = f"https://api.allorigins.win/raw?url={quote(mymemory_url)}"
        data = requests.get(proxy_url, timeout=20).json()
        t = data['responseData']['translatedText']
        if t and "WARNING" not in t:
            print("ترجم بـ Proxy")
            return t
    except Exception as e:
        print("Proxy فشل:", e)

    return "ما قدرتش نترجم، عاود جرب"

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        update = telebot.types.Update.de_json(request.get_data().decode('UTF-8'))
        if update.message and update.message.text:
            chat_id = update.message.chat.id
            text = update.message.text.strip()
            if text == "/start":
                bot.send_message(chat_id, "اهلا بيك في Simsim 👋\nابعثلي أي نص، وانا نترجمو ليك")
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
