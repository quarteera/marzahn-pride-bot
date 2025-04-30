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
async def send_language_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, from_start=False):
    keyboard = [
        [InlineKeyboardButton("English 🇬🇧", callback_data=f'lang_en{"_start" if from_start else ""}')],
        [InlineKeyboardButton("Deutsch 🇩🇪", callback_data=f'lang_de{"_start" if from_start else ""}')],
        [InlineKeyboardButton("Русский 🇷🇺", callback_data=f'lang_ru{"_start" if from_start else ""}')],
        [InlineKeyboardButton("Українська 🇺🇦", callback_data=f'lang_uk{"_start" if from_start else ""}')],
    ]
    markup = InlineKeyboardMarkup(keyboard)

    lang_code = context.user_data.get("lang","ru")

    if update.message:
        await update.message.reply_text(translations["choose_language"][lang_code], reply_markup=markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(translations["choose_language"][lang_code], reply_markup=markup)

# Handle language selection via buttons
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    callback_data = query.data
    from_start = "_start" in callback_data

    lang_code = callback_data.replace("lang_", "").replace("_start", "")
    context.user_data["lang"] = lang_code

    await query.edit_message_text(translations["language_chosen"][lang_code])

    # Only send the description message if this was called from /start
    if from_start:
        await description(update, context)

# Send description message
async def description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set

    # Send the description message in the selected language
    if update.callback_query:
        await update.callback_query.message.reply_text(translations["description"][lang_code])
    elif update.message:
        await update.message.reply_text(translations["description"][lang_code])

# Handle /start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if the user already has a language set
    if context.user_data.get("lang"):
        # User already has a language, send description directly
        await description(update, context)
    else:
        # User is new, send language picker first with from_start flag
        await send_language_menu(update, context, from_start=True)

# Handle /language command
async def language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_language_menu(update, context)

# Handle /route command
async def route(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set
    route_pic_path = "./resources/marzahn-route-map.jpg"
    # Send the description message in the selected language
    if update.callback_query:
        await update.callback_query.message.reply_photo(photo=route_pic_path, caption=translations["route"][lang_code], parse_mode="HTML")
    elif update.message:
        await update.message.reply_photo(photo=route_pic_path, caption=translations["route"][lang_code], parse_mode="HTML")

# Handle /festival command
async def festival(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set

    # Send the description message in the selected language
    if update.callback_query:
        await update.callback_query.message.reply_text(translations["festival"][lang_code])
    elif update.message:
        await update.message.reply_text(translations["festival"][lang_code])

# Handle /help command
async def send_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set

    # Send the description message in the selected language
    if update.callback_query:
        await update.callback_query.message.reply_text(translations["help"][lang_code])
    elif update.message:
        await update.message.reply_text(translations["help"][lang_code])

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
    app.add_handler(CommandHandler("help", send_help))
    app.add_handler(CommandHandler("route", route))
    app.add_handler(CommandHandler("festival", festival))
    # app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(set_language, pattern=r'^lang_'))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
