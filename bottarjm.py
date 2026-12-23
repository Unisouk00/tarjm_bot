import telebot
import requests
import os
from flask import Flask, request

TOKEN = os.getenv("TOKEN")
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

def translate(word, langpair):
    url = f"https://api.mymemory.translated.net/get?q={word}&langpair={langpair}"
    try:
        data = requests.get(url).json()
        return data['responseData']['translatedText']
    except:
        return "ما قدرتش نترجم"

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "ابعثلي أي نص، وانا نترجمو ليك")

@bot.message_handler(func=lambda m: True)
def handle(message):
    text = message.text.strip()
    if any('\u0600' <= c <= '\u06FF' for c in text):
        en = translate(text, "ar|en")
        fr = translate(text, "ar|fr")
        bot.reply_to(message, f"انجليزي: {en}\nفرنسي: {fr}")
    else:
        ar = translate(text, "en|ar")
        bot.reply_to(message, f"عربي: {ar}")

# هذا هو الـ webhook تاع Render
@app.route('/' + TOKEN, methods=['POST'])
def webhook():
    json_str = request.get_data().decode('UTF-8')
    update = telebot.types.Update.de_json(json_str)
    bot.process_new_updates([update])
    return "OK", 200

@app.route('/')
def index():
    return "البوت يخدم!"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))