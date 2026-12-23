import telebot
import requests
import os
from flask import Flask, request
from urllib.parse import quote

TOKEN = os.getenv("TOKEN", "").strip()
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

# حط ايميلك هنا، باش MyMemory يعطيك 50000 حرف في النهار
EMAIL = "madjed.biskra@gmail.com"

def translate_one(chunk, src, dest):
    # المحاولة 1: Lingva
    try:
        url = f"https://lingva.ml/api/v1/{src}/{dest}/{quote(chunk)}"
        data = requests.get(url, timeout=15).json()
        if "translation" in data and data["translation"]:
            return data["translation"]
    except Exception as e:
        print("Lingva failed:", e)

    # المحاولة 2: MyMemory بالايميل
    try:
        url = f"https://api.mymemory.translated.net/get?q={quote(chunk)}&langpair={src}|{dest}&de={EMAIL}"
        data = requests.get(url, timeout=15).json()
        t = data['responseData']['translatedText']
        if t and "WARNING" not in t and "YOU USED" not in t:
            return t
    except Exception as e:
        print("MyMemory failed:", e)

    return None

def translate(word, src, dest):
    # حماية: إذا النص أطول من 1000 حرف، نرفضوه باش ما ياكلش الحصة
    if len(word) > 1000:
        return "النص طويل بزاف، ابعث 1000 حرف برك (حوالي 10 سطور)"

    # نقصمو النص الطويل لقطع صغار تاع 400 حرف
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
                # إذا النص انجليزي ولا فرنسي، نترجموه للعربي
                ar = translate(text, "en", "ar")
                # إذا الترجمة خرجت انجليزي كيما دخلت، نجربو من الفرنسي
                if ar.lower().strip() == text.lower().strip():
                    ar = translate(text, "fr", "ar")
                bot.send_message(chat_id, f"عربي: {ar}")

    except Exception as e:
        print("WEBHOOK ERROR:", e)
    return "OK", 200

@app.route('/')
def index():
    return "البوت يخدم!"
