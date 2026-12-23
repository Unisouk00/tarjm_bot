import telebot
import requests
import os
from flask import Flask, request

TOKEN = os.getenv("TOKEN", "").strip()
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def translate_google(word, src, dest):
    url = "https://translate.googleapis.com/translate_a/single"
    params = {"client": "gtx", "sl": src, "tl": dest, "dt": "t", "q": word}
    data = requests.get(url, params=params, headers=HEADERS, timeout=10).json()
    return "".join([part[0] for part in data[0] if part[0]])

def translate_mymemory(word, src, dest):
    url = f"https://api.mymemory.translated.net/get?q={word}&langpair={src}|{dest}"
    data = requests.get(url, headers=HEADERS, timeout=10).json()
    text = data['responseData']['translatedText']
    if "MYMEMORY WARNING" in text or "YOU USED ALL" in text:
        raise Exception("MyMemory limit")
    return text

def translate_libre(word, src, dest):
    url = "https://libretranslate.com/translate"
    payload = {"q": word, "source": src, "target": dest, "format": "text"}
    data = requests.post(url, json=payload, headers=HEADERS, timeout=10).json()
    return data['translatedText']

def translate(word, langpair):
    src, dest = langpair.split("|")
    # نجربو 3 مرات، واحد ورا واحد
    for func in [translate_google, translate_mymemory, translate_libre]:
        try:
            result = func(word, src, dest)
            if result and "WARNING" not in result:
                return result
        except Exception as e:
            print("Translate try failed:", e)
            continue
    return "ما قدرتش نترجم، عاود جرب بعد شوية"

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        json_str = request.get_data().decode('UTF-8')
        update = telebot.types.Update.de_json(json_str)
        if update.message and update.message.text:
            chat_id = update.message.chat.id
            text = update.message.text.strip()
            if text == "/start":
                bot.send_message(chat_id, "ابعثلي أي نص، وانا نترجمو ليك")
            elif any('\u0600' <= c <= '\u06FF' for c in text):
                en = translate(text, "ar|en")
                fr = translate(text, "ar|fr")
                bot.send_message(chat_id, f"انجليزي: {en}\nفرنسي: {fr}")
            else:
                ar = translate(text, "en|ar")
                bot.send_message(chat_id, f"عربي: {ar}")
    except Exception as e:
        print("WEBHOOK ERROR:", e)
    return "OK", 200

@app.route('/')
def index():
    return "البوت يخدم!"
