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
import asyncio
from datetime import datetime
from i18n import translations
import socket
from aiohttp import ClientError
from mylogger import logger, config_logger
from functools import wraps

ENABLE_SHUTDOWN = False

# Load environment variables from secrets file
load_dotenv(dotenv_path="./resources/secrets.env")

BOT_TOKEN = os.getenv("BOT_TOKEN")

admin_ids_raw = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = set(map(int, admin_ids_raw.split(",")))

DEFAULT_LANGUAGE = "en"

config_logger()


def check_admin(handler_func):
    @wraps(handler_func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        lang_code = context.user_data.get("lang", DEFAULT_LANGUAGE)

        if ENABLE_SHUTDOWN and user_id not in ADMIN_IDS:
            try:
                if update.message:
                    await update.message.reply_text(translations["shutdown"][lang_code])
                elif update.callback_query:
                    await update.callback_query.answer(translations["shutdown"][lang_code], show_alert=True)
            except Exception as e:
                print(f"Failed to notify user {user_id}: {e}")
            return None  # Don't call the actual function
        else:
            return await handler_func(update, context, *args, **kwargs)
    return wrapper


# Decorator to retry network operations with exponential backoff
async def retry_on_exception(func, *args, max_retries=3, delay=2, **kwargs):
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except (asyncio.TimeoutError, ClientError, socket.gaierror, OSError) as e:
            # Handle network-related errors with retry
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
            # Non-network errors are not retried
            logger.error(f"Non-retriable error in {func.__name__}: {str(e)}")
            raise
    return None


# Generate main menu with buttons based on user language
def main_menu(lang_code):
    menu = [
        [InlineKeyboardButton(translations["help_button"][lang_code], callback_data=f'help')],
        # [InlineKeyboardButton(translations["festival_button"][lang_code], callback_data=f'festival'),
        [InlineKeyboardButton(translations["route_button"][lang_code], callback_data=f'route')],
        [InlineKeyboardButton(translations["description_button"][lang_code], callback_data=f'description'),
         InlineKeyboardButton(translations["language_button"][lang_code], callback_data=f'language')],
        [InlineKeyboardButton(translations["donate_button"][lang_code],
                              url=f"https://www.paypal.com/cgi-bin/webscr?cmd=_s-xclick&hosted_button_id=PP3MPFQ5C5VGL")],
    ]
    return InlineKeyboardMarkup(menu)


# Display language selection menu
async def send_language_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, from_start=False):
    # Create language selection buttons
    keyboard = [
        [InlineKeyboardButton(translations["language_menu_button"]["en"],
                              callback_data=f'lang_en{"_start" if from_start else ""}')],
        [InlineKeyboardButton(translations["language_menu_button"]["de"],
                              callback_data=f'lang_de{"_start" if from_start else ""}')],
        [InlineKeyboardButton(translations["language_menu_button"]["ru"],
                              callback_data=f'lang_ru{"_start" if from_start else ""}')],
        [InlineKeyboardButton(translations["language_menu_button"]["uk"],
                              callback_data=f'lang_uk{"_start" if from_start else ""}')],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    lang_code = context.user_data.get("lang", DEFAULT_LANGUAGE)
    message_text = translations["language_menu_message"][lang_code]
    overwrite = context.user_data.get("overwrite", False)

    chat_id = update.effective_chat.id
    old_msg_id = context.user_data.get("last_buttons_msg_id")

    try:
        # Clean up previous menu buttons if they exist
        if old_msg_id:
            try:
                await retry_on_exception(context.bot.edit_message_reply_markup,
                                         chat_id=chat_id,
                                         message_id=old_msg_id,
                                         reply_markup=None
                                         )
            except Exception as e:
                logger.warning(f"Could not remove old buttons: {e}")

        # Send new menu message based on context
        logger.info(f"Sending language menu to user {update.effective_user.id} in {lang_code}")
        if update.callback_query:
            if overwrite:
                msg = await retry_on_exception(update.callback_query.edit_message_text, message_text,
                                               reply_markup=markup)
            else:
                msg = await retry_on_exception(update.callback_query.message.reply_text, message_text,
                                               reply_markup=markup)
        elif update.message:
            msg = await retry_on_exception(update.message.reply_text, message_text, reply_markup=markup)
        else:
            logger.warning(f"Failed to send language menu: both update.callback_query and update.message are None")
            return

        # Store message ID for future button management
        if msg:
            context.user_data["last_buttons_msg_id"] = msg.message_id
        context.user_data["overwrite"] = True

    except Exception as e:
        logger.error(f"Failed to send language menu: {str(e)}")


# Process language selection from buttons
@check_admin
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    try:
        logger.info(f"User {update.effective_user.id} selecting language")
        await retry_on_exception(query.answer)

        callback_data = query.data
        from_start = "_start" in callback_data

        # Extract language code from callback data
        lang_code = callback_data.replace("lang_", "").replace("_start", "")
        context.user_data["lang"] = lang_code
        logger.info(f"User {update.effective_user.id} selected language: {lang_code}")

        markup = main_menu(lang_code)
        message_text = translations["language_chosen_message"][lang_code]

        chat_id = update.effective_chat.id
        old_msg_id = context.user_data.get("last_buttons_msg_id")

        # Clean up previous menu buttons if they exist
        if old_msg_id:
            try:
                await retry_on_exception(context.bot.edit_message_reply_markup,
                                         chat_id=chat_id,
                                         message_id=old_msg_id,
                                         reply_markup=None
                                         )
            except Exception as e:
                logger.warning(f"Could not remove old buttons: {e}")

        # Update or send message based on context
        if from_start:
            markup = None
        msg = await retry_on_exception(query.edit_message_text, message_text, reply_markup=markup)

        # Track message IDs for button management
        if msg and not from_start:
            context.user_data["last_buttons_msg_id"] = msg.message_id
        else:
            context.user_data["last_buttons_msg_id"] = None

        context.user_data["overwrite"] = False

        # If this was triggered from start command, continue to description
        if from_start:
            await description(update, context)

    except Exception as e:
        logger.error(f"Failed to set language: {str(e)}")


# Send bot description
@check_admin
async def description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", DEFAULT_LANGUAGE)
    message_text = translations["description_message"][lang_code]
    markup = main_menu(lang_code)
    overwrite = context.user_data.get("overwrite", False)

    chat_id = update.effective_chat.id
    old_msg_id = context.user_data.get("last_buttons_msg_id")

    try:
        # Clean up previous menu buttons if they exist
        if old_msg_id:
            try:
                await retry_on_exception(context.bot.edit_message_reply_markup,
                                         chat_id=chat_id,
                                         message_id=old_msg_id,
                                         reply_markup=None
                                         )
            except Exception as e:
                logger.warning(f"Could not remove old buttons: {e}")

        # Send or edit message based on context
        logger.info(f"Sending description to user {update.effective_user.id} in {lang_code}")
        if update.callback_query:
            if overwrite:
                msg = await retry_on_exception(update.callback_query.edit_message_text, message_text,
                                               reply_markup=markup, parse_mode="HTML")
            else:
                msg = await retry_on_exception(update.callback_query.message.reply_text, text=message_text,
                                               reply_markup=markup, parse_mode="HTML")
        elif update.message:
            msg = await retry_on_exception(update.message.reply_text, message_text, reply_markup=markup,
                                           parse_mode="HTML")
        else:
            logger.warning(f"Failed to send description: both update.callback_query and update.message are None")
            return

        # Track message ID for button management
        if msg:
            context.user_data["last_buttons_msg_id"] = msg.message_id
        context.user_data["overwrite"] = True

    except Exception as e:
        logger.error(f"Failed to send description: {str(e)}")


# Handle start command - entry point for new users
@check_admin
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info(f"User {update.effective_user.id} started the bot")
    # Check if user has a language preference already
    if context.user_data.get("lang"):
        # User already has a language, send description directly
        await description(update, context)
    else:
        # New user, send language picker first
        await send_language_menu(update, context, from_start=True)


# Handle language command - allows changing language preference
@check_admin
async def language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info(f"User {update.effective_user.id} requested language menu")
    await send_language_menu(update, context)


# Show route map and information
@check_admin
async def route(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", DEFAULT_LANGUAGE)
    route_pic_path = "./resources/marzahn-route-map.jpg"
    caption = translations["route_message"][lang_code]
    markup = main_menu(lang_code)
    chat_id = update.effective_chat.id
    old_msg_id = context.user_data.get("last_buttons_msg_id")

    try:
        # Clean up previous menu buttons if they exist
        if old_msg_id:
            try:
                await retry_on_exception(context.bot.edit_message_reply_markup,
                                         chat_id=chat_id,
                                         message_id=old_msg_id,
                                         reply_markup=None
                                         )
            except Exception as e:
                logger.warning(f"Could not remove old buttons: {e}")

        # Send photo with route information
        logger.info(f"Sending route information to user {update.effective_user.id} in {lang_code}")
        msg = None
        if update.callback_query:
            msg = await retry_on_exception(
                update.callback_query.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )
        elif update.message:
            msg = await retry_on_exception(
                update.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )

        # Track message ID for button management
        if msg:
            context.user_data["last_buttons_msg_id"] = msg.message_id
        context.user_data["overwrite"] = False

    except Exception as e:
        logger.error(f"Failed to send route information: {str(e)}")


# Show festival map and information
@check_admin
async def festival(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", DEFAULT_LANGUAGE)
    route_pic_path = "./resources/festival_map.png"
    caption = translations["festival_message"][lang_code]
    markup = main_menu(lang_code)
    chat_id = update.effective_chat.id
    old_msg_id = context.user_data.get("last_buttons_msg_id")

    try:
        # Clean up previous menu buttons if they exist
        if old_msg_id:
            try:
                await retry_on_exception(context.bot.edit_message_reply_markup,
                                         chat_id=chat_id,
                                         message_id=old_msg_id,
                                         reply_markup=None
                                         )
            except Exception as e:
                logger.warning(f"Could not remove old buttons: {e}")

        # Send photo with festival information
        logger.info(f"Sending festival information to user {update.effective_user.id} in {lang_code}")
        msg = None
        if update.callback_query:
            msg = await retry_on_exception(
                update.callback_query.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )
        elif update.message:
            msg = await retry_on_exception(
                update.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )

        # Track message ID for button management
        if msg:
            context.user_data["last_buttons_msg_id"] = msg.message_id
        context.user_data["overwrite"] = False

    except Exception as e:
        logger.error(f"Failed to send festival information: {str(e)}")


# Show help information with map
@check_admin
async def send_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = context.user_data.get("lang", DEFAULT_LANGUAGE)
    route_pic_path = "./resources/help_map.png"
    caption = translations["help_message"][lang_code]
    markup = main_menu(lang_code)
    chat_id = update.effective_chat.id
    old_msg_id = context.user_data.get("last_buttons_msg_id")

    try:
        # Clean up previous menu buttons if they exist
        if old_msg_id:
            try:
                await retry_on_exception(context.bot.edit_message_reply_markup,
                                         chat_id=chat_id,
                                         message_id=old_msg_id,
                                         reply_markup=None
                                         )
            except Exception as e:
                logger.warning(f"Could not remove old buttons: {e}")

        # Send photo with help information
        logger.info(f"Sending help information to user {update.effective_user.id} in {lang_code}")
        msg = None
        if update.callback_query:
            msg = await retry_on_exception(
                update.callback_query.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )
        elif update.message:
            msg = await retry_on_exception(
                update.message.reply_photo,
                photo=route_pic_path,
                caption=caption,
                parse_mode="HTML",
                reply_markup=markup
            )

        # Track message ID for button management
        if msg:
            context.user_data["last_buttons_msg_id"] = msg.message_id
        context.user_data["overwrite"] = False

    except Exception as e:
        logger.error(f"Failed to send help information: {str(e)}")


# Handle photo messages
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("state", "")
    try:
        logger.info(f"User {update.effective_user.id} sent a photo")
        photo = update.message.photo[-1]  # The highest resolution
        file = await retry_on_exception(photo.get_file)

        # Ensure pictures directory exists
        os.makedirs("pictures", exist_ok=True)

        # Generate timestamped filename
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"pictures/pic_{timestamp}.jpg"

        # Save the file
        await retry_on_exception(file.download_to_drive, filename)
        await retry_on_exception(update.message.reply_text,
                                 "Your photo has been saved! You can send me new photos at any time!")
        logger.info(f"Photo from user {update.effective_user.id} saved as {filename}")
    except Exception as e:
        logger.error(f"Failed to handle photo: {str(e)}")
        try:
            await update.message.reply_text("Sorry, I couldn't save your photo. Please try again later.")
        except:
            logger.error("Failed to send error message for photo handling")


# Main entry point - configure and start the bot
def main():
    try:
        logger.info("Starting bot")
        # Set up persistence to save user data between restarts
        persistence = PicklePersistence(filepath="bot_data.pkl")
        app = ApplicationBuilder().token(BOT_TOKEN).persistence(persistence).build()

        # Register command handlers
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("language", language))
        app.add_handler(CommandHandler("help", send_help))
        app.add_handler(CommandHandler("route", route))
        app.add_handler(CommandHandler("festival", festival))
        # app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

        # Register callback query handlers for menu buttons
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


if __name__ == "__main__":
    main()
