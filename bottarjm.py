import telebot
import requests
import os
from flask import Flask, request

TOKEN = os.getenv("TOKEN", "").strip()
print("TOKEN يبدا بـ:", TOKEN[:7] if TOKEN else "فارغ!")
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

def translate(word, langpair):
    url = f"https://api.mymemory.translated.net/get?q={word}&langpair={langpair}"
    try:
        data = requests.get(url, timeout=10).json()
        return data['responseData']['translatedText']
    except Exception as e:
        print("Translate error:", e)
        return "ما قدرتش نترجم"

@bot.message_handler(commands=['start'])
def start(message):
    print("وصلت رسالة /start من:", message.chat.id)
    bot.send_message(message.chat.id, "ابعثلي أي نص، وانا نترجمو ليك")
    print("رديت على /start")

@bot.message_handler(func=lambda m: True)
def handle(message):
    print("وصلت رسالة عادية:", message.text)
    try:
        text = message.text.strip()
        if any('\u0600' <= c <= '\u06FF' for c in text):
            en = translate(text, "ar|en")
            fr = translate(text, "ar|fr")
            bot.send_message(message.chat.id, f"انجليزي: {en}\nفرنسي: {fr}")
        else:
            ar = translate(text, "en|ar")
            bot.send_message(message.chat.id, f"عربي: {ar}")
        print("رديت على الرسالة")
    except Exception as e:
        print("Handle error:", e)

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        json_str = request.get_data().decode('UTF-8')
        print("WEBHOOK وصل:", json_str[:300])
        update = telebot.types.Update.de_json(json_str)
        bot.process_new_updates([update])
        print("UPDATE تعالج")
    except Exception as e:
        print("WEBHOOK ERROR:", e)
    return "OK", 200

@app.route('/')
def index():
    return "البوت يخدم!"
