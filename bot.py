from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.error import BadRequest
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
import logging
import asyncio
from datetime import datetime
from i18n import translations
from logging.handlers import TimedRotatingFileHandler
import gzip
import shutil
import socket
from aiohttp import ClientError
import signal
import atexit
import sys

# Load variables from .env into the environment
load_dotenv(dotenv_path="./resources/secrets.env")

BOT_TOKEN = os.getenv("BOT_TOKEN")

# Configure logging
logger = logging.getLogger("Marzahn-Pride-Bot")
# Set the logger to the lowest level you want to capture (INFO)
logger.setLevel(logging.INFO)

# Base log directory
log_dir = "/home/eggcitedraccoon/Documents/Quarteera/marzahn-pride-bot/logs"

# Compress rotated logs function
def compress_rotated_log(source, dest):
    with open(source, 'rb') as f_in:
        with gzip.open(dest + ".gz", 'wb') as f_out:
            shutil.copyfileobj(f_in, f_out)
    os.remove(source)

# Create formatter (same for both handlers)
log_formatter = logging.Formatter(
    "%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%a %d-%m-%Y %H:%M:%S"
)

# 1. WARNING level handler
warning_log_path = os.path.join(log_dir, "bot_warnings.log")
warning_handler = TimedRotatingFileHandler(
    warning_log_path,
    when="d",     # rotate daily
    interval=1,   # every day
    backupCount=5 # keep 5 old logs
)
warning_handler.setLevel(logging.WARNING)  # Only WARNING and above
warning_handler.setFormatter(log_formatter)
warning_handler.rotator = compress_rotated_log

# 2. INFO level handler
info_log_path = os.path.join(log_dir, "bot_info.log")
info_handler = TimedRotatingFileHandler(
    info_log_path,
    when="d",     # rotate daily
    interval=1,   # every day
    backupCount=5 # keep 5 old logs
)
info_handler.setLevel(logging.INFO)  # INFO and above
info_handler.setFormatter(log_formatter)
info_handler.rotator = compress_rotated_log

# 3. Console handler (keeping this from your original config)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(log_formatter)

# Add all handlers to logger
logger.addHandler(warning_handler)
logger.addHandler(info_handler)
logger.addHandler(stream_handler)

# Retry decorator for async functions
async def retry_on_exception(func, *args, max_retries=3, delay=2, **kwargs):
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except (asyncio.TimeoutError, ClientError, socket.gaierror, OSError) as e:
            if attempt < max_retries - 1:
                wait_time = delay * (2 ** attempt)
                logger.warning(
                    f"Network-related error in {func.__name__}: {str(e)}. Retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                )
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"Failed to execute {func.__name__} after {max_retries} attempts: {str(e)}")
                raise
        except Exception as e:
            # For all other exceptions, do not retry
            logger.error(f"Non-retriable error in {func.__name__}: {str(e)}")
            raise
    return None

# Main meny buttons layout
def main_menu(lang_code):
    menu = [
        [InlineKeyboardButton(translations["help_button"][lang_code], callback_data=f'help')],
        [InlineKeyboardButton(translations["festival_button"][lang_code], callback_data=f'festival'),
        InlineKeyboardButton(translations["route_button"][lang_code], callback_data=f'route')],
        [InlineKeyboardButton(translations["description_button"][lang_code], callback_data=f'description'),
        InlineKeyboardButton(translations["language_button"][lang_code], callback_data=f'language')],
        [InlineKeyboardButton(translations["donate_button"][lang_code], callback_data=f'donate')],
    ]
    return InlineKeyboardMarkup(menu)

# Function to show the language selection menu
async def send_language_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, from_start=False):
    keyboard = [
        [InlineKeyboardButton(translations["language_menu_button"]["en"], callback_data=f'lang_en{"_start" if from_start else ""}')],
        [InlineKeyboardButton(translations["language_menu_button"]["de"], callback_data=f'lang_de{"_start" if from_start else ""}')],
        [InlineKeyboardButton(translations["language_menu_button"]["ru"], callback_data=f'lang_ru{"_start" if from_start else ""}')],
        [InlineKeyboardButton(translations["language_menu_button"]["uk"], callback_data=f'lang_uk{"_start" if from_start else ""}')],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    lang_code = context.user_data.get("lang","ru")
    message_text = translations["language_menu_message"][lang_code]
    try:
        logger.info(f"Sending language menu to user {update.effective_user.id}")
        if update.message:
            await retry_on_exception(update.message.reply_text, message_text, reply_markup=markup)
        elif update.callback_query:
            await retry_on_exception(update.callback_query.edit_message_text, message_text, reply_markup=markup)
    except Exception as e:
        logger.error(f"Failed to send language menu: {str(e)}")

# Handle language selection via buttons
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    try:
        logger.info(f"User {update.effective_user.id} selecting language")
        await retry_on_exception(query.answer)

        callback_data = query.data
        from_start = "_start" in callback_data

        lang_code = callback_data.replace("lang_", "").replace("_start", "")
        context.user_data["lang"] = lang_code
        logger.info(f"User {update.effective_user.id} selected language: {lang_code}")

        markup = main_menu(lang_code)
        if from_start:
            markup = None
        await retry_on_exception(query.edit_message_text, translations["language_chosen_message"][lang_code], reply_markup=markup)

        # Only send the description message if this was called from /start
        if from_start:
            await description(update, context)
    except Exception as e:
        logger.error(f"Failed to set language: {str(e)}")

# Send description message
async def description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set
    message_text = translations["description_message"][lang_code]
    markup = main_menu(lang_code)
    try:
        logger.info(f"Sending description to user {update.effective_user.id} in {lang_code}")
        if update.callback_query:
            await retry_on_exception(update.callback_query.edit_message_text, message_text,reply_markup=markup)
        elif update.message:
            await retry_on_exception(update.message.reply_text, message_text,reply_markup=markup)
    except Exception as e:
        logger.error(f"Failed to send description: {str(e)}")

# Handle /start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info(f"User {update.effective_user.id} started the bot")
    # Check if the user already has a language set
    if context.user_data.get("lang"):
        # User already has a language, send description directly
        await description(update, context)
    else:
        # User is new, send language picker first with from_start flag
        await send_language_menu(update, context, from_start=True)

# Handle /language command
async def language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info(f"User {update.effective_user.id} requested language menu")
    await send_language_menu(update, context)

# Handle /route command
async def route(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set
    route_pic_path = "./resources/marzahn-route-map.jpg"
    caption = translations["route_message"][lang_code]
    markup = main_menu(lang_code)
    try:
        logger.info(f"Sending route information to user {update.effective_user.id} in {lang_code}")
        if update.callback_query:
            await retry_on_exception(
                update.callback_query.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )
        elif update.message:
            await retry_on_exception(
                update.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )
    except Exception as e:
        logger.error(f"Failed to send route information: {str(e)}")

# Handle /festival command
async def festival(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set
    message_text = translations["festival_message"][lang_code]
    markup = main_menu(lang_code)
    try:
        logger.info(f"Sending festival information to user {update.effective_user.id} in {lang_code}")
        if update.callback_query:
            await retry_on_exception(update.callback_query.edit_message_text, message_text, reply_markup=markup)
        elif update.message:
            await retry_on_exception(update.message.reply_text, message_text,reply_markup=markup)
    except BadRequest as e:
        if "no text in the message to edit" in str(e).lower():
            await update.effective_chat.send_message(
                message_text,
                reply_markup=markup,
                parse_mode="HTML"
            )
        else:
            raise
    except Exception as e:
        logger.error(f"Failed to send festival information: {str(e)}")

# Handle /help command
async def send_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", "ru")  # Default to Russian if not set
    message_text = translations["help_message"][lang_code]
    markup = main_menu(lang_code)
    try:
        logger.info(f"Sending help information to user {update.effective_user.id} in {lang_code}")
        if update.callback_query:
            await retry_on_exception(update.callback_query.edit_message_text, message_text,reply_markup=markup)
        elif update.message:
            await retry_on_exception(update.message.reply_text, message_text,reply_markup=markup)
    except Exception as e:
        logger.error(f"Failed to send help information: {str(e)}")

# Function to handle photo messages
# async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     try:
#         logger.info(f"User {update.effective_user.id} sent a photo")
#         photo = update.message.photo[-1]  # The highest resolution
#         file = await retry_on_exception(photo.get_file)
#
#         # Ensure pictures directory exists
#         os.makedirs("pictures", exist_ok=True)
#
#         # Generate timestamped filename
#         timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
#         filename = f"pictures/pic_{timestamp}.jpg"
#
#         # Save the file
#         await retry_on_exception(file.download_to_drive, filename)
#         await retry_on_exception(update.message.reply_text, "Your photo has been saved! You can send me new photos at any time!")
#         logger.info(f"Photo from user {update.effective_user.id} saved as {filename}")
#     except Exception as e:
#         logger.error(f"Failed to handle photo: {str(e)}")
#         try:
#             await update.message.reply_text("Sorry, I couldn't save your photo. Please try again later.")
#         except:
#             logger.error("Failed to send error message for photo handling")


# Set up the main function to run the bot
def main():
    try:
        logger.info("Starting bot")
        persistence = PicklePersistence(filepath="bot_data.pkl")
        app = ApplicationBuilder().token(BOT_TOKEN).persistence(persistence).build()

        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("language", language))
        app.add_handler(CommandHandler("help", send_help))
        app.add_handler(CommandHandler("route", route))
        app.add_handler(CommandHandler("festival", festival))
        # app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

        app.add_handler(CallbackQueryHandler(set_language, pattern=r'^lang_'))
        app.add_handler(CallbackQueryHandler(send_help, pattern=r'help'))
        app.add_handler(CallbackQueryHandler(festival, pattern=r'festival'))
        app.add_handler(CallbackQueryHandler(route, pattern=r'route'))
        app.add_handler(CallbackQueryHandler(description, pattern=r'description'))
        app.add_handler(CallbackQueryHandler(language, pattern=r'language'))

        logger.info("Bot is running...")
        print("Bot is running...")
        app.run_polling()
    except Exception as e:
        logger.critical(f"Bot crashed: {str(e)}")
        raise

# Register shutdown handlers to log when the bot is turned off
def shutdown_handler():
    logger.info("Bot is turned off...")
    # Ensure logs are flushed
    for handler in logger.handlers:
        handler.flush()

# Register the function to be called on normal program termination
atexit.register(shutdown_handler)

# Register signal handlers for common termination signals
def signal_handler(sig, frame):
    logger.info(f"Received signal {sig}, shutting down...")
    sys.exit(0)  # This will trigger the atexit handlers

# Register for common termination signals
signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
signal.signal(signal.SIGTERM, signal_handler)  # Terminal termination

if __name__ == "__main__":
    main()
