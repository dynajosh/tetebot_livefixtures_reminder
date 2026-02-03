import os
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler
import database
import bot_handlers
import monitor

# Load environment variables
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", 60))

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def setup_monitoring(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start the background monitoring job for this chat."""
    chat_id = update.effective_chat.id
    
    if context.job_queue is None:
        await update.message.reply_text(
            "❌ Error: Job Queue is not initialized.\n"
            "Please ensure 'apscheduler' is installed and you are using Python 3.8+."
        )
        return

    # Check if job already exists
    current_jobs = context.job_queue.get_jobs_by_name(f"monitor_{chat_id}")
    if current_jobs:
        await update.message.reply_text("Monitoring is already active for this chat.")
        return

    context.job_queue.run_repeating(
        monitor.monitor_matches,
        interval=POLL_INTERVAL,
        first=10,
        chat_id=chat_id,
        name=f"monitor_{chat_id}"
    )
    await update.message.reply_text(f"🚀 Monitoring started! Checking every {POLL_INTERVAL}s.")

if __name__ == "__main__":
    # Initialize database
    database.init_db()
    
    # Build the application
    application = ApplicationBuilder().token(TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", bot_handlers.start))
    application.add_handler(CommandHandler("add", bot_handlers.add_team))
    application.add_handler(CommandHandler("remove", bot_handlers.remove_team))
    application.add_handler(CommandHandler("list", bot_handlers.list_teams))
    application.add_handler(CommandHandler("history", bot_handlers.history))
    application.add_handler(CommandHandler("monitor", setup_monitoring))
    application.add_handler(CallbackQueryHandler(bot_handlers.team_selection_callback))
    
    print("Bot is starting...")
    application.run_polling()
