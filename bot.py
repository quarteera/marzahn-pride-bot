from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
    PicklePersistence,
    CallbackQueryHandler
)
from dotenv import load_dotenv
import os
from datetime import datetime
from i18n import translations

# Load variables from .env into the environment
load_dotenv(dotenv_path="./resources/secrets.env")
token = os.getenv("BOT_TOKEN")

# Function to show the language selection menu
async def send_language_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("English 🇬🇧", callback_data='lang_en')],
        [InlineKeyboardButton("Deutsch 🇩🇪", callback_data='lang_de')],
        [InlineKeyboardButton("Русский 🇷🇺", callback_data='lang_ru')],
        [InlineKeyboardButton("Українська 🇺🇦", callback_data='lang_uk')],
    ]
    markup = InlineKeyboardMarkup(keyboard)

    lang_code = "ru"
    if context.user_data["lang"]:
        lang_code = context.user_data["lang"]

    if update.message:
        await update.message.reply_text(translations["choose_language"][lang_code], reply_markup=markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(translations["choose_language"][lang_code], reply_markup=markup)

# Handle language selection via buttons
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang_code = query.data.replace("lang_", "")
    context.user_data["lang"] = lang_code
    await query.edit_message_text(translations["language_chosen"][lang_code])


# Handle /start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_language_menu(update, context)

# Handle /language command
async def language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_language_menu(update, context)




# Function to handle photo messages
# async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     photo = update.message.photo[-1]  # The highest resolution
#     file = await photo.get_file()
#
#     # Ensure pictures directory exists
#     os.makedirs("pictures", exist_ok=True)
#
#     # Generate timestamped filename
#     timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
#     filename = f"pictures/pic_{timestamp}.jpg"
#
#     # Save the file
#     await file.download_to_drive(filename)
#     await update.message.reply_text("Your photo has been saved! You can send me new photos at any time!")


# Set up the main function to run the bot
def main():
    persistence = PicklePersistence(filepath="bot_data.pkl")
    app = ApplicationBuilder().token(token).persistence(persistence).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("language", language))
    # app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(set_language, pattern=r'^lang_'))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
