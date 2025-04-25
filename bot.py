from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
from dotenv import load_dotenv
import os
from datetime import datetime
import asyncio

# Load variables from .env into the environment
load_dotenv(dotenv_path="./resources/secrets.env")
token = os.getenv("BOT_TOKEN")


# Function to handle /start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send me a photo, and I'll save it!")


# Function to handle photo messages
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]  # The highest resolution
    file = await photo.get_file()

    # Ensure pictures directory exists
    os.makedirs("pictures", exist_ok=True)

    # Generate timestamped filename
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"pictures/pic_{timestamp}.jpg"

    # Save the file
    await file.download_to_drive(filename)
    await update.message.reply_text("Your photo has been saved! You can sent me new photos at any time!")


# Set up the main function to run the bot
def main():
    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    app.run_polling()


if __name__ == "__main__":
    main()
