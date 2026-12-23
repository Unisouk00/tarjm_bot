import telebot
import requests
import os
from flask import Flask, request

TOKEN = os.getenv("TOKEN", "").strip()
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

def translate(word, langpair):
    src, dest = langpair.split("|")
    try:
        url = "https://translate.googleapis.com/translate_a/single"
        params = {"client": "gtx", "sl": src, "tl": dest, "dt": "t", "q": word}
        data = requests.get(url, params=params, timeout=10).json()
        result = "".join([part[0] for part in data[0]])
        return result
    except Exception as e:
        print("Translate error:", e)
        return "ما قدرتش نترجم"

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
