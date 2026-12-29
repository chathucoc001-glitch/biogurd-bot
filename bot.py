import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import httpx
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = "9137865871:AAFsTlk4MR7Eac3xDSgBS31VVvkVCuthxFM"
DB_CHANNEL = -1005789954793

group_settings = {}

# Render sleep වෙන එක නවත්තන්න පොඩි web server එකක්
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass

def run_health_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()

async def save_group_setting(context, group_id, data):
    try:
        payload = json.dumps({"group_id": group_id, "data": data})
        await context.bot.send_message(
            chat_id=DB_CHANNEL, 
            text=f"<code>{payload}</code>", 
            parse_mode="HTML"
        )
    except Exception as e:
        print("DB Save Error:", e)

async def send_ephemeral(chat_id, user_id, text, reply_markup=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "receiver_user_id": user_id
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup.to_dict()
    async with httpx.AsyncClient() as client:
        return await client.post(url, json=payload)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 BioGuard Bot වෙත සාදරයෙන් පිළිගනිමු!")

async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    current = group_settings.get(chat_id, {"bio_check": True})
    status = "ON" if current["bio_check"] else "OFF"
    
    keyboard = [
        [InlineKeyboardButton(f"🔗 Bio Check: {status}", callback_data="toggle_bio")],
        [InlineKeyboardButton("❌ Close", callback_data="close")]
    ]
    await send_ephemeral(
        chat_id, user_id, 
        f"⚙️ Group Settings\nBio Check: {status}", 
        InlineKeyboardMarkup(keyboard)
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    user_id = query.from_user.id

    if query.data == "close":
        await send_ephemeral(chat_id, user_id, "❌ Settings closed.")
    elif query.data == "toggle_bio":
        current = group_settings.get(chat_id, {"bio_check": True})
        current["bio_check"] = not current["bio_check"]
        group_settings[chat_id] = current
        await save_group_setting(context, chat_id, current)
        status = "ON" if current["bio_check"] else "OFF"
        await send_ephemeral(chat_id, user_id, f"✅ Bio Check: {status}")

def main():
    threading.Thread(target=run_health_server, daemon=True).start()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("settings", settings))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
