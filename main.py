import os
import logging
import asyncio
from flask import Flask
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# --- LOGGING ---
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# --- FLASK SERVER (For Render & Cron-job.org) ---
app = Flask(__name__)

@app.route('/')
def home():
    # Jab cron-job.org is url ko hit karega, bot active rahega
    return "Bot is running 24/7!"

@app.route('/health')
def health():
    return "OK", 200

# --- CONFIGURATION ---
TOKEN = os.getenv("BOT_TOKEN")
try:
    ADMIN_ID = int(os.getenv("ADMIN_ID"))
except (TypeError, ValueError):
    ADMIN_ID = 0

# --- BOT LOGIC ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Hello {update.effective_user.first_name}!\nKiya bolna chahoge?")

async def handle_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id == ADMIN_ID:
        if update.message.reply_to_message:
            try:
                original_msg = update.message.reply_to_message.text or update.message.reply_to_message.caption
                target_user_id = original_msg.split("ID: ")[1].split("\n")[0].strip()
                await update.message.copy(chat_id=target_user_id)
            except Exception as e:
                await update.message.reply_text("❌ Error: Reply ke liye ID wala message use karein.")
    else:
        info_header = f"📩 **New Message**\nID: {user_id}\nName: {update.effective_user.first_name}\n\n"
        try:
            if update.message.text:
                await context.bot.send_message(chat_id=ADMIN_ID, text=info_header + update.message.text)
            else:
                await context.bot.send_message(chat_id=ADMIN_ID, text=info_header)
                await update.message.copy(chat_id=ADMIN_ID)
        except Exception as e:
            logger.error(f"Send error: {e}")

# --- BOT INITIALIZATION ---
# Is tareeke se bot background mein chalega aur Flask main thread mein
ptb_application = Application.builder().token(TOKEN).build()

async def setup_bot():
    ptb_application.add_handler(CommandHandler("start", start))
    ptb_application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_chat))
    await ptb_application.initialize()
    await ptb_application.start()
    await ptb_application.updater.start_polling()
    logger.info("Telegram Bot started in background...")

# Background task start karne ke liye
loop = asyncio.get_event_loop()
loop.run_until_complete(setup_bot())

# Render is 'app' object ko Gunicorn ke through chalayega
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
