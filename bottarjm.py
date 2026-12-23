"""
Telegram Arabic / English / French translator for Render.

Render Web Service:
    Build Command: pip install -r requirements.txt
    Start Command: gunicorn bottarjm:app

Set the environment variable BOT_TOKEN in Render.
"""

import asyncio
import logging
import os
import threading

from flask import Flask, jsonify
from deep_translator import GoogleTranslator
from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

LANGUAGES = {
    "العربية 🇩🇿": "ar",
    "English 🇬🇧": "en",
    "Français 🇫🇷": "fr",
}
LANGUAGE_NAMES = {"ar": "العربية", "en": "English", "fr": "Français"}

KEYBOARD = ReplyKeyboardMarkup(
    [["العربية 🇩🇿", "English 🇬🇧"], ["Français 🇫🇷"]],
    resize_keyboard=True,
    input_field_placeholder="اختر لغة الترجمة",
)

# Flask WSGI app required by: gunicorn bottarjm:app
app = Flask(__name__)

_bot_thread = None
_bot_lock = threading.Lock()


@app.get("/")
def home():
    return jsonify(
        status="online",
        service="Telegram Translator Bot",
        languages=["Arabic", "English", "French"],
    )


@app.get("/health")
def health():
    return jsonify(status="ok"), 200


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["target_language"] = "ar"
    await update.message.reply_text(
        "👋 مرحبا!بك في Tarjm\n\n"
        "أرسل نصاً بالعربية أو الإنجليزية أو الفرنسية، وسأكتشف لغته "
        "وأترجمه إلى اللغة التي تختارها.\n\n"
        "لغة الترجمة الحالية: العربية 🇩🇿\n"
        "استعمل الأزرار أسفل الشاشة لتغييرها.\n\n"
        "Welcome! Send me a text in Arabic, English, or French.",
        reply_markup=KEYBOARD,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 طريقة الاستعمال:\n"
        "1. اختر اللغة التي تريد الترجمة إليها.\n"
        "2. أرسل النص بأي واحدة من اللغات الثلاث.\n"
        "3. سأرسل لك الترجمة.\n\n"
        "/start — تشغيل البوت\n"
        "/lang — تغيير لغة الترجمة\n"
        "/help — المساعدة",
        reply_markup=KEYBOARD,
    )


async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "اختر اللغة التي تريد أن أترجم إليها:",
        reply_markup=KEYBOARD,
    )


def translate_text(text: str, target: str) -> str:
    return GoogleTranslator(source="auto", target=target).translate(text)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()

    if text in LANGUAGES:
        target = LANGUAGES[text]
        context.user_data["target_language"] = target
        await update.message.reply_text(
            f"✅ تم اختيار لغة الترجمة: {LANGUAGE_NAMES[target]}\n"
            "أرسل النص الذي تريد ترجمته.",
            reply_markup=KEYBOARD,
        )
        return

    if not text:
        await update.message.reply_text("أرسل نصاً كتابياً من فضلك.")
        return

    target = context.user_data.get("target_language", "ar")
    status_message = await update.message.reply_text("⏳ جارٍ الترجمة...")

    try:
        translated = await asyncio.to_thread(translate_text, text, target)
        if not translated:
            raise RuntimeError("Empty translation result")

        await status_message.edit_text(
            f"🌐 الترجمة إلى {LANGUAGE_NAMES[target]}:\n\n{translated}"
        )
    except Exception:
        logger.exception("Translation failed")
        await status_message.edit_text(
            "❌ تعذرت الترجمة حالياً. تحقق من اتصال الإنترنت وحاول مجدداً."
        )


async def telegram_bot_runner():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing in Render.")

    telegram_app = Application.builder().token(BOT_TOKEN).build()
    telegram_app.add_handler(CommandHandler("start", start_command))
    telegram_app.add_handler(CommandHandler("help", help_command))
    telegram_app.add_handler(CommandHandler("lang", lang_command))
    telegram_app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    await telegram_app.initialize()
    await telegram_app.start()
    await telegram_app.updater.start_polling()
    logger.info("Telegram translator bot started.")

    # Keep the event loop alive for polling and message handling.
    try:
        await asyncio.Event().wait()
    finally:
        await telegram_app.updater.stop()
        await telegram_app.stop()
        await telegram_app.shutdown()


def run_bot_thread():
    try:
        asyncio.run(telegram_bot_runner())
    except Exception:
        logger.exception("Telegram bot stopped unexpectedly.")


def start_bot_once():
    global _bot_thread
    with _bot_lock:
        if _bot_thread is None or not _bot_thread.is_alive():
            _bot_thread = threading.Thread(
                target=run_bot_thread,
                name="telegram-bot",
                daemon=True,
            )
            _bot_thread.start()


# Start polling when Gunicorn imports bottarjm:app.
# Use one Gunicorn worker on Render to avoid starting duplicate pollers.
start_bot_once()
