"""
Marzahn Pride Bot
"""
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.error import Forbidden, BadRequest
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
    CallbackQueryHandler,
    Application
)
from typing import Optional
from db import SQLitePersistence
from dotenv import load_dotenv
import os
import asyncio
from datetime import datetime
from i18n import messages, buttons
import socket
from aiohttp import ClientError
from mylogger import logger, config_logger
from functools import wraps
from add_frame import add_custom_frame, UnsupportedImageError, ImageSizeError
import json
import re
import sqlite3

# Load environment variables from secrets file
load_dotenv(dotenv_path=".env")


class AdminAuthenticator:
    """Class for handling admin authentication and access control"""

    def __init__(self, bot_config):
        self.bot_config = bot_config

    @staticmethod
    async def show_shutdown(update: Update, context: ContextTypes.DEFAULT_TYPE):
        lang_code = BotConfig.get_lang_code(update, context)
        user_id = update.effective_user.id
        try:
            if update.message:
                await update.message.reply_text(messages["shutdown"][lang_code])
            elif update.callback_query:
                await update.callback_query.answer(messages["shutdown"][lang_code], show_alert=True)
        except Exception as e:
            logger.error(f"Failed to notify user {user_id} ({update.effective_user.username}): {e}")

    def check_shutdown(self, handler_func):
        """Decorator to check if the user is admin before executing handler"""

        @wraps(handler_func)
        async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
            user_id = update.effective_user.id
            if self.bot_config.get_shutdown_status() and user_id not in {admin["id"] for admin in self.bot_config.ADMIN_IDS}:
                await self.show_shutdown(update, context)
                return None  # Don't call the actual function
            else:
                return await handler_func(update, context, *args, **kwargs)

        return wrapper


class RateLimiter:
    """Class to handle rate limiting for bot commands and actions"""

    def __init__(self, network_retry, window_seconds=60, max_requests=5, media_window_seconds=300,
                 max_media_requests=3):
        """
        Initialize the rate limiter with default values

        Args:
            window_seconds: Time window in seconds for general commands
            max_requests: Maximum number of requests allowed in the window
            media_window_seconds: Time window in seconds for media operations (photos)
            max_media_requests: Maximum number of media operations allowed in the window
        """
        self.network_retry = network_retry

        self.window_seconds = window_seconds
        self.max_requests = max_requests
        self.media_window_seconds = media_window_seconds
        self.max_media_requests = max_media_requests

        # Dictionary to track user request timestamps
        self.user_requests = {}  # {user_id: [timestamps]}
        self.user_media_requests = {}  # {user_id: [timestamps]}

        # Cleanup timer - Remove old timestamps every 10 minutes
        self.last_cleanup = datetime.now()
        self.cleanup_interval = 600  # 10 minutes in seconds

    def _cleanup_old_requests(self):
        """Remove expired timestamps to prevent memory growth"""
        current_time = datetime.now()

        # Only run cleanup periodically
        if (current_time - self.last_cleanup).total_seconds() < self.cleanup_interval:
            return

        self.last_cleanup = current_time
        general_cutoff = current_time.timestamp() - self.window_seconds
        media_cutoff = current_time.timestamp() - self.media_window_seconds

        # Clean general requests
        for user_id in list(self.user_requests.keys()):
            self.user_requests[user_id] = [
                ts for ts in self.user_requests[user_id]
                if ts > general_cutoff
            ]
            if not self.user_requests[user_id]:
                del self.user_requests[user_id]

        # Clean media requests
        for user_id in list(self.user_media_requests.keys()):
            self.user_media_requests[user_id] = [
                ts for ts in self.user_media_requests[user_id]
                if ts > media_cutoff
            ]
            if not self.user_media_requests[user_id]:
                del self.user_media_requests[user_id]

        logger.debug(
            f"Rate limiter cleanup complete. Tracking {len(self.user_requests)} users for general requests and {len(self.user_media_requests)} users for media requests")

    def check_rate_limit(self, user_id, is_media=False):
        """
        Check if a user has exceeded their rate limit

        Args:
            user_id: The user's ID
            is_media: Whether this is a media request (photo processing)

        Returns:
            tuple: (is_allowed, remaining_time_seconds)
              - is_allowed: True if the request is allowed, False if rate limited
              - remaining_time_seconds: If rate limited, seconds until the next request is allowed
        """
        self._cleanup_old_requests()
        current_time = datetime.now().timestamp()

        if is_media:
            # Handle media requests rate limiting
            window = self.media_window_seconds
            max_requests = self.max_media_requests
            request_dict = self.user_media_requests
        else:
            # Handle general requests rate limiting
            window = self.window_seconds
            max_requests = self.max_requests
            request_dict = self.user_requests

        # Initialize the user's request history if not present
        if user_id not in request_dict:
            request_dict[user_id] = []

        # Count requests in the current window
        cutoff_time = current_time - window
        recent_requests = [ts for ts in request_dict[user_id] if ts > cutoff_time]

        # Check if the user has exceeded the limit
        if len(recent_requests) >= max_requests:
            # Calculate time until oldest request expires
            oldest_request = min(recent_requests)
            time_until_reset = int(oldest_request + window - current_time) + 1
            return False, time_until_reset

        # User is within limits, record this request
        request_dict[user_id].append(current_time)
        return True, 0

    def check_rate_limit_decorator(self, is_media=False):
        """
        Decorator that applies rate limiting to handler functions

        Args:
            is_media: Whether the decorated function handles media

        Returns:
            Decorated function with rate limiting applied
        """

        def decorator(handler_func):
            @wraps(handler_func)
            async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
                user_id = update.effective_user.id
                username = update.effective_user.username
                stored_username = context.user_data.get("username", None)

                # Check if username is stored in user_data and update it if necessary
                if username is not None and stored_username != username:
                    context.user_data["username"] = username
                    logger.debug(f"Updated username for user {user_id} to {username}")

                # Allow admins to bypass rate limits, not for now
                if user_id in {admin["id"] for admin in BotConfig.ADMIN_IDS}:
                    return await handler_func(update, context, *args, **kwargs)

                # Check rate limit for other users
                allowed, wait_time = self.check_rate_limit(user_id, is_media)

                if not allowed:
                    # User is rate-limited
                    lang_code = BotConfig.get_lang_code(update, context)
                    minutes = wait_time // 60
                    seconds = wait_time % 60

                    if minutes > 0:
                        time_str = f"{minutes}{messages['minutes'][lang_code]} {seconds}{messages['seconds'][lang_code]}"
                    else:
                        time_str = f"{seconds}{messages['seconds'][lang_code]}"

                    rate_limit_message = messages["rate_limit"][lang_code].format(time=time_str)

                    try:
                        if update.callback_query:
                            await self.network_retry.retry_on_exception(update.callback_query.answer,
                                                                        rate_limit_message, show_alert=True)
                        elif update.message:
                            await self.network_retry.retry_on_exception(update.message.reply_text, rate_limit_message)
                    except Exception as e:
                        logger.error(
                            f"Failed to send rate limit message to user {user_id} ({update.effective_user.username}): {e}")

                    logger.warning(
                        f"Rate limit applied to user {user_id} ({update.effective_user.username}) (Wait: {wait_time}s)")
                    return None

                # If not rate limited, proceed with the handler
                return await handler_func(update, context, *args, **kwargs)

            return wrapper

        return decorator


class NetworkRetry:
    """Class for handling network retry logic"""

    # noinspection PyTypeChecker
    @staticmethod
    async def retry_on_exception(func, *args, max_retries=3, delay=2, **kwargs):
        """Retry network operations with exponential backoff"""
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


# noinspection PyTypeChecker
class BotConfig:
    """Class for storing bot configuration"""
    # Load from environment variables

    BOT_TOKEN = os.getenv("BOT_TOKEN")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

    CONFIG_FILE_PATH = "data/config.json"
    ADMIN_IDS = []  # Will store full admin objects (dictionaries with id and name)
    ENABLE_SHUTDOWN = True
    DEFAULT_LANGUAGE = "en"

    @classmethod
    async def delete_user_from_persistence(cls, user_id: int, app: Optional[Application] = None, db_path: str = "data/bot_data.sqlite"):
        """
        Delete a user from persistence storage.

        Args:
            user_id (int): The user ID to delete
            app (Optional[Application]): The application instance with persistence. If provided, uses the application's
                                        persistence to delete the user. Otherwise, directly connects to the database.
            db_path (str): Path to the SQLite database file. Only used if app is None.
        """
        if app and app.persistence:
            # Use the application's persistence to delete the user
            await app.persistence.drop_user_data(user_id)
            logger.info(f"Deleted user {user_id} using application persistence")
        else:
            # Fallback to direct database connection
            logger.warning(f"Using direct database connection to delete user {user_id}")
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM user_data WHERE user_id = ?", (user_id,))
                conn.commit()

    def __init__(self):
        self._load_config()

    @classmethod
    def _load_config(cls):
        """Load admin IDs and names from the JSON file"""
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(cls.CONFIG_FILE_PATH), exist_ok=True)

            if os.path.exists(cls.CONFIG_FILE_PATH):
                with open(cls.CONFIG_FILE_PATH, 'r') as f:
                    data = json.load(f)
                    cls.ADMIN_IDS = data.get("admins", [])
                    cls.ENABLE_SHUTDOWN = data.get("shutdown", True)
                    logger.info(f"Loaded {len(cls.ADMIN_IDS)} admins from file, shutdown status: {cls.ENABLE_SHUTDOWN}")
            else:
                # Create an empty config file if it doesn't exist
                logger.info("Config file not found, creating empty file")
                cls.save_config()
        except Exception as e:
            logger.error(f"Error loading admin IDs: {e}")

    @classmethod
    def save_config(cls):
        """Save current admin list to JSON file"""
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(cls.CONFIG_FILE_PATH), exist_ok=True)

            with open(cls.CONFIG_FILE_PATH, 'w') as f:
                json.dump({"admins": cls.ADMIN_IDS, "shutdown": cls.ENABLE_SHUTDOWN}, f, indent=2)
            logger.info(f"Saved {len(cls.ADMIN_IDS)} admins to file, shutdown status: {cls.ENABLE_SHUTDOWN}")
        except Exception as e:
            logger.error(f"Error saving admin IDs: {e}")

    @classmethod
    def add_admin(cls, admin_id, admin_name=None):
        """Add or update an admin"""
        try:
            admin_id = int(admin_id)
            # Default name if none provided
            if not admin_name:
                admin_name = f"Admin {admin_id}"

            # Check if already exists
            for admin in cls.ADMIN_IDS:
                if admin["id"] == admin_id:
                    # Update the name if admin already exists
                    admin["name"] = admin_name
                    cls.save_config()
                    logger.info(f"Updated admin {admin_id} with name '{admin_name}'")
                    return True

            # Add a new admin
            cls.ADMIN_IDS.append({"id": admin_id, "name": admin_name})
            cls.save_config()
            logger.info(f"User {admin_id} added as admin with name '{admin_name}'")
            return True
        except ValueError:
            logger.error(f"Invalid admin ID format: {admin_id}")
            return False
        except Exception as e:
            logger.error(f"Error adding new admin ID: {e}")
            return False

    @classmethod
    def remove_admin(cls, admin_id):
        """Remove an admin"""
        try:
            admin_id = int(admin_id)
            # Check if admin exists
            for i, admin in enumerate(cls.ADMIN_IDS):
                if admin["id"] == admin_id:
                    removed = cls.ADMIN_IDS.pop(i)
                    cls.save_config()
                    logger.info(f"Removed admin {admin_id} ({removed['name']})")
                    return True
            logger.warning(f"Admin {admin_id} not found")
            return False
        except ValueError:
            logger.error(f"Invalid admin ID format: {admin_id}")
            return False
        except Exception as e:
            logger.error(f"Error removing admin ID: {e}")
            return False

    @classmethod
    def get_lang_code(cls, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get the language code for a user"""
        if context.user_data.get("lang"):
            return context.user_data.get("lang")
        elif update.effective_user.language_code:
            return update.effective_user.language_code
        else:
            return cls.DEFAULT_LANGUAGE

    @classmethod
    def get_shutdown_status(cls):
        return cls.ENABLE_SHUTDOWN

    @classmethod
    def set_shutdown_status(cls, status):
        cls.ENABLE_SHUTDOWN = status
        cls.save_config()


class UIBuilder:
    """Class for building UI elements like menus and keyboards"""

    @staticmethod
    def main_menu(lang_code):
        """Generate the main menu with buttons based on the user's language"""
        menu = [
            [InlineKeyboardButton(buttons["help"][lang_code], callback_data='help')],
            # [InlineKeyboardButton(buttons["festival_map"][lang_code], callback_data='festival_map'),
            [InlineKeyboardButton(buttons["festival_program"][lang_code], callback_data='festival_program'),
             InlineKeyboardButton(buttons["route"][lang_code], callback_data='route')],
            [InlineKeyboardButton(buttons["description"][lang_code], callback_data='description'),
             InlineKeyboardButton(buttons["language"][lang_code], callback_data='language')],
            [InlineKeyboardButton(buttons["frame"][lang_code], callback_data='frame')],
            [InlineKeyboardButton(buttons["donate"][lang_code],
                                  url=f"https://www.paypal.com/cgi-bin/webscr?cmd=_s-xclick&hosted_button_id=PP3MPFQ5C5VGL")],
        ]
        return InlineKeyboardMarkup(menu)

    @staticmethod
    def language_menu(from_start=False):
        """Create language selection buttons"""
        keyboard = [
            [InlineKeyboardButton(buttons["language_menu"]["en"],
                                  callback_data=f'lang_en{"_start" if from_start else ""}')],
            [InlineKeyboardButton(buttons["language_menu"]["de"],
                                  callback_data=f'lang_de{"_start" if from_start else ""}')],
            [InlineKeyboardButton(buttons["language_menu"]["ru"],
                                  callback_data=f'lang_ru{"_start" if from_start else ""}')],
            [InlineKeyboardButton(buttons["language_menu"]["uk"],
                                  callback_data=f'lang_uk{"_start" if from_start else ""}')],
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def back_menu(lang_code):
        """
        Create a simple back button menu that returns to the description screen.

        Args:
            lang_code (str): The language code to use for the button text

        Returns:
            InlineKeyboardMarkup: A markup with a single back button
        """
        return InlineKeyboardMarkup(
            [[InlineKeyboardButton(buttons["back"][lang_code], callback_data='description')]])


class MessageSender:
    """Class for handling message sending and editing logic"""

    def __init__(self, network_retry, admin_authenticator, bot_config):
        self.network_retry = network_retry
        self.admin_authenticator = admin_authenticator
        self.bot_config = bot_config
        self.photo_cache = {}  # Cache for photo files to avoid re-uploading the same file

    async def send_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE, message_tag,
                           markup=None, new_overwrite=False, new_state="menu", filepath=None, custom_message=None,
                           parse_mode="HTML"):
        """Send or edit messages with proper error handling and button management"""
        user_id = update.effective_user.id
        username = update.effective_user.username
        lang_code = BotConfig.get_lang_code(update, context)
        if message_tag:
            message_text = messages[message_tag][lang_code]
        else:
            message_text = custom_message
            message_tag = f"Custom message: '{message_text[:40]}{'...' if len(message_text) > 40 else ''}'"
        overwrite = context.user_data.get("overwrite", False)

        # Track feature usage via message tag in metrics
        if update.callback_query:
            from mylogger import metrics
            callback_data = update.callback_query.data
            if callback_data:
                metrics.log_callback(user_id, username, callback_data)

        chat_id = update.effective_chat.id
        old_msg_id = context.user_data.get("last_msg_id", None)
        old_msg_buttons = context.user_data.get("last_msg_buttons", False)

        try:
            # Clean up previous menu buttons if they exist
            if old_msg_buttons and markup:
                try:
                    await self.network_retry.retry_on_exception(
                        context.bot.edit_message_reply_markup,
                        chat_id=chat_id,
                        message_id=old_msg_id,
                        reply_markup=None
                    )
                except Exception as e:
                    logger.warning(f"Could not remove old buttons: {e}")

            # Send or edit the message based on context
            logger.debug(
                f"Sending {message_tag} to user {update.effective_user.id} ({update.effective_user.username}) in {lang_code}")
            if filepath is None:
                if update.callback_query:
                    if overwrite:
                        msg = await self.network_retry.retry_on_exception(
                            update.callback_query.edit_message_text,
                            message_text,
                            reply_markup=markup,
                            parse_mode=parse_mode
                        )
                    else:
                        msg = await self.network_retry.retry_on_exception(
                            update.callback_query.message.reply_text,
                            text=message_text,
                            reply_markup=markup,
                            parse_mode=parse_mode
                        )
                elif update.message:
                    msg = await self.network_retry.retry_on_exception(
                        update.message.reply_text,
                        message_text,
                        reply_markup=markup,
                        parse_mode=parse_mode
                    )
                else:
                    logger.warning(
                        f"Failed to send {message_tag}: both update.callback_query and update.message are None")
                    return
            else:
                # Check if the photo is already cached
                if filepath in self.photo_cache:
                    logger.debug(f"Photo {filepath} already cached")
                    photo_id = self.photo_cache[filepath]
                else:
                    logger.debug(f"Photo {filepath} hasn't been cached. Uploading from the disk")
                    photo_id = filepath

                if update.callback_query:
                    msg = await self.network_retry.retry_on_exception(
                        update.callback_query.message.reply_photo,
                        photo=photo_id,
                        caption=message_text,
                        parse_mode=parse_mode,
                        reply_markup=markup
                    )
                elif update.message:
                    msg = await self.network_retry.retry_on_exception(
                        update.message.reply_photo,
                        photo=photo_id,
                        caption=message_text,
                        parse_mode=parse_mode,
                        reply_markup=markup
                    )
                else:
                    logger.warning(
                        f"Failed to send {message_tag}: both update.callback_query and update.message are None")
                    return
                if filepath not in self.photo_cache:
                    logger.debug(f"Caching photo {filepath}")
                    self.photo_cache[filepath] = msg.photo[-1].file_id

            # Track message ID for button management
            if markup:
                context.user_data["last_msg_id"] = msg.message_id
                context.user_data["last_msg_buttons"] = True
            else:
                context.user_data["last_msg_buttons"] = False
            context.user_data["overwrite"] = new_overwrite
            context.user_data["state"] = new_state
        except Exception as e:
            logger.error(f"Failed to send {message_tag}: {str(e)}")
            # Log error in metrics
            from mylogger import metrics
            metrics.log_error(user_id, username, "message_send_error", f"{message_tag}: {str(e)}")

    async def broadcast_msg(self, user_data, message_dict, bot, parse_mode = "Markdown"):
        """
        Send a message to all users in user_data according to their language code
        using the provided message_sender.

        Args:
            user_data (dict): Dictionary containing user data with language codes
            message_dict (dict): Dictionary containing messages in different languages
                                Format: {language_code: message_text}
            bot: The bot instance for sending messages
            parse_mode (str): Parse mode for the message, default to Markdown.

        Returns:
            tuple: (success_count, failure_count, skipped, users_to_remove)
        """
        success_count = 0
        failure_count = 0
        skipped = 0
        users_to_remove = []  # List to store user IDs that should be removed

        logger.info(f"Starting broadcast to {len(user_data)} users")

        for user_id, data in user_data.items():
            # Convert user_id to integer if it's a string
            user_id_int = int(user_id)
            if self.bot_config.get_shutdown_status() and user_id not in {admin["id"] for admin in
                                                                         self.admin_authenticator.admin_ids}:
                continue
            # Get the user's language code, default to English if not found
            lang_code = data.get("lang", BotConfig.DEFAULT_LANGUAGE)

            # If the language code is not in the message dictionary, skip
            if lang_code not in message_dict:
                logger.debug(f"No message available for user {user_id} with language {lang_code}")
                skipped += 1
                continue

            # Get the message for the user's language
            message_text = message_dict[lang_code]

            try:
                # Send or edit the message based on context
                logger.debug(
                    f"Sending broadcast message to user {user_id} in {lang_code}: '{message_text[:40]}{'...' if len(message_text) > 40 else ''}'")

                old_msg_id = data.get("last_msg_id", None)
                old_msg_buttons = data.get("last_msg_buttons", False)
                # Clean up previous menu buttons if they exist
                if old_msg_buttons:
                    try:
                        await self.network_retry.retry_on_exception(
                            bot.edit_message_reply_markup,
                            chat_id=user_id_int,
                            message_id=old_msg_id,
                            reply_markup=None
                        )
                    except Exception as e:
                        logger.warning(f"Could not remove old buttons: {e}")

                # Send the message with retry logic
                msg = await self.network_retry.retry_on_exception(
                    bot.send_message,
                    chat_id=user_id_int,
                    reply_markup=UIBuilder.back_menu(lang_code),
                    text=message_text,
                    parse_mode=parse_mode
                )
                data["last_msg_id"] = msg.message_id
                data["last_msg_buttons"] = True
                data["overwrite"] = False
                logger.debug(f"Successfully sent broadcast message to user {user_id} in {lang_code}")
                success_count += 1

                # Small delay to avoid hitting rate limits
                await asyncio.sleep(0.1)
            except Forbidden:
                logger.debug(f"User {user_id} has blocked the bot. Adding to removal list.")
                users_to_remove.append(user_id)  # Add to removal list instead of trying to pop
                failure_count += 1
            except BadRequest as e:
                if "chat not found" in str(e).lower():
                    logger.debug(f"User {user_id} deleted the chat. Adding to removal list.")
                    users_to_remove.append(user_id)  # Add to removal list instead of trying to pop
                    failure_count += 1
                else:
                    logger.warning(f"BadRequest for user {user_id}: {e}")
                    failure_count += 1
            except Exception as e:
                logger.error(f"Unexpected error while broadcasting to {user_id}: {e}", exc_info=True)
                failure_count += 1

        logger.info(f"Broadcast completed. Success: {success_count}, Failures: {failure_count}, Users to remove: {len(users_to_remove)}")
        return success_count, failure_count, skipped, users_to_remove


# noinspection PyTypeChecker
class CommandHandlers:
    """Class for handling bot commands and callbacks"""

    def __init__(self, admin_authenticator, message_sender, ui_builder, rate_limiter, bot_config):
        """
        Initialize the command handlers with required dependencies.

        This constructor sets up all command handlers with appropriate decorators
        for admin authentication and rate limiting.

        Args:
            admin_authenticator (AdminAuthenticator): For checking admin permissions
            message_sender (MessageSender): For sending messages to users
            ui_builder (UIBuilder): For building UI elements like menus
            rate_limiter (RateLimiter): For limiting request rates
        """
        self.admin_authenticator = admin_authenticator
        self.message_sender = message_sender
        self.ui_builder = ui_builder
        self.rate_limiter = rate_limiter
        self.bot_config = bot_config
        # Apply admin check decorator to all command handlers
        # Note: The rate limiter is applied after the admin check
        self.start = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._start))
        self.language = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._language))
        self.set_language = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._set_language))
        self.description = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._description))
        self.route = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._route))
        self.festival_program = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._festival_program))
        self.festival_map = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._festival_map))
        self.send_help = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._send_help))
        self.frame = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._frame))
        self.handle_msg = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._handle_msg))
        self.count_users = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._count_users))
        self.broadcast = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._broadcast))
        self.broadcast_html = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._broadcast_html))
        self.add_admin = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._add_admin))
        self.get_metrics_report = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._get_metrics_report))
        self.set_shutdown = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._set_shutdown))
        self.delete_admin = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._delete_admin))
        self.list_admins = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator()(self._list_admins))

        # Media handling has its own rate limiter with different parameters
        self.handle_photo = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator(is_media=True)(self._handle_photo))
        self.handle_file = self.admin_authenticator.check_shutdown(
            self.rate_limiter.check_rate_limit_decorator(is_media=True)(self._handle_file))

    async def _start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle start command - entry point for new users"""
        user_id = update.effective_user.id
        username = update.effective_user.username
        logger.info(f"User {user_id} ({username}) started the bot")

        # Track command usage in metrics
        from mylogger import metrics
        metrics.log_command(user_id, username, "/start")

        # Check if this is a new user (by checking context.user_data)
        is_new_user = not bool(context.user_data)
        if is_new_user:
            metrics.start_session(user_id, username, is_new_user=True)
            # New user, send language picker first
            await self._send_language_menu(update, context, from_start=True)
        else:
            # User already has a language, send description directly
            await self._description(update, context)

    async def _send_language_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE, from_start=False):
        """Display language selection menu"""
        markup = self.ui_builder.language_menu(from_start)
        await self.message_sender.send_message(
            update, context, "language_menu",
            markup=markup, new_overwrite=True, new_state="menu"
        )

    async def _language(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle language command - allows changing language preference"""
        logger.debug(f"User {update.effective_user.id} ({update.effective_user.username}) requested language menu")
        await self._send_language_menu(update, context)

    async def _set_language(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Process language selection from buttons"""
        query = update.callback_query
        user_id = update.effective_user.id
        username = update.effective_user.username

        try:
            logger.debug(f"User {user_id} ({username}) selecting language")
            await NetworkRetry.retry_on_exception(query.answer)

            callback_data = query.data
            from_start = "_start" in callback_data

            # Extract language code from callback data
            lang_code = callback_data.replace("lang_", "").replace("_start", "")
            context.user_data["lang"] = lang_code
            logger.debug(f"User {user_id} ({username}) selected language: {lang_code}")

            # Log language selection in metrics
            from mylogger import metrics
            metrics.log_language_choice(user_id, username, lang_code)

            # Update or send a message based on context
            if from_start:
                await self.message_sender.send_message(
                    update, context, "language_chosen",
                    markup=None, new_overwrite=False, new_state="menu"
                )
                await self.message_sender.send_message(
                    update, context, "description",
                    markup=self.ui_builder.main_menu(lang_code),
                    new_overwrite=True, new_state="menu"
                )
            else:
                await self.message_sender.send_message(
                    update, context, "language_chosen",
                    markup=self.ui_builder.main_menu(lang_code),
                    new_overwrite=True, new_state="menu"
                )
        except Exception as e:
            logger.error(f"Failed to set language: {str(e)}")
            # Log error in metrics
            from mylogger import metrics
            metrics.log_error(user_id, username, "set_language_error", str(e))

    async def _description(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Send bot description"""
        lang_code = BotConfig.get_lang_code(update, context)
        await self.message_sender.send_message(
            update, context, "description",
            markup=self.ui_builder.main_menu(lang_code),
            new_overwrite=True, new_state="menu")

    async def _route(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show route map and information"""
        lang_code = BotConfig.get_lang_code(update, context)
        await self.message_sender.send_message(
            update, context, "route",
            markup=self.ui_builder.main_menu(lang_code),
            new_overwrite=False, new_state="menu",
            filepath=f"./resources/maps/route_map_{lang_code}.png"
        )

    async def _festival_program(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show festival program"""
        lang_code = BotConfig.get_lang_code(update, context)
        await self.message_sender.send_message(
            update, context, "festival_program",
            markup=self.ui_builder.main_menu(lang_code),
            new_overwrite=False, new_state="menu"
        )

    async def _festival_map(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show festival map"""
        lang_code = BotConfig.get_lang_code(update, context)
        await self.message_sender.send_message(
            update, context, "festival_map",
            markup=self.ui_builder.main_menu(lang_code),
            new_overwrite=False, new_state="menu",
            filepath=f"./resources/maps/festival_map_{lang_code}.png"
        )

    async def _send_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show help information with the map"""
        lang_code = BotConfig.get_lang_code(update, context)
        filepath = f"./resources/maps/help_map_{lang_code}.png"
        await self.message_sender.send_message(
            update, context, "help",
            markup=self.ui_builder.main_menu(lang_code),
            new_overwrite=False, new_state="menu",
            filepath=filepath
        )

    async def _frame(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /frame command"""
        lang_code = BotConfig.get_lang_code(update, context)
        await self.message_sender.send_message(
            update, context, "frame_request",
            markup=self.ui_builder.back_menu(lang_code), new_overwrite=True, new_state="frame"
        )

    async def _handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo messages"""
        msg = update.message
        user_id = update.effective_user.id
        username = update.effective_user.username

        logger.debug(f"User {user_id} ({username}) sent a photo")

        # Log photo submission in metrics
        from mylogger import metrics
        metrics.log_photo_submission(user_id, username)

        state = context.user_data.get("state", "menu")
        lang_code = BotConfig.get_lang_code(update, context)

        # Clean up old media group entries (once per session)
        self._cleanup_media_groups(context)

        if state == "menu":
            await self.message_sender.send_message(
                update, context, "no_photo_expected",
                markup=None,
                new_overwrite=False, new_state="menu")
            await self._description(update, context)
            return
        elif state == "frame":
            if msg.media_group_id:
                # Check if this is part of a media group (album)
                if msg.media_group_id:
                    # Initialize processed media groups if needed
                    if "processed_media_groups" not in context.user_data:
                        context.user_data["processed_media_groups"] = {}

                    # If we've already responded to this media group, ignore
                    if msg.media_group_id in context.user_data["processed_media_groups"]:
                        return

                    # Mark this media group as processed with the current timestamp
                    context.user_data["processed_media_groups"][msg.media_group_id] = datetime.now().timestamp()

                    # Send the message requesting a single photo instead
                    await self.message_sender.send_message(
                        update, context, "single_photo_request",
                        markup=self.ui_builder.back_menu(lang_code),
                        new_overwrite=True, new_state="frame")
                    return
            else:
                try:
                    photo = update.message.photo[-1]  # The highest resolution
                    file = await self.message_sender.network_retry.retry_on_exception(photo.get_file)

                    # Ensure pictures directory exists
                    os.makedirs("pictures", exist_ok=True)

                    # Generate timestamped filename
                    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                    filename = f"pictures/pic_{timestamp}.jpg"

                    # Save the file
                    await self.message_sender.network_retry.retry_on_exception(file.download_to_drive, filename)
                    logger.debug(
                        f"Photo from user {update.effective_user.id} ({update.effective_user.username}) saved as {filename}")

                    # Apply frame
                    try:
                        route_pic_path = add_custom_frame(image_path=filename, lang_code=lang_code)
                        logger.debug(
                            f"Photo from user {update.effective_user.id} ({update.effective_user.username}) with applied frame saved as {route_pic_path}")
                    except UnsupportedImageError as e:
                        logger.warning(f"Unsupported image format: {e}")
                        await self.message_sender.send_message(
                            update, context, "frame_warning",
                            markup=None,
                            new_overwrite=False, new_state="frame")
                        await self._frame(update, context)
                        os.remove(filename)
                        return
                    except ImageSizeError as e:
                        logger.warning(f"Image size is unsupported: {e}")
                        await self.message_sender.send_message(
                            update, context, "frame_size_warning",
                            markup=None,
                            new_overwrite=False, new_state="frame")
                        await self._frame(update, context)
                        os.remove(filename)
                        return

                    # Send the framed photo back to the user
                    await self.message_sender.send_message(
                        update, context, "frame_response",
                        markup=self.ui_builder.main_menu(lang_code),
                        new_overwrite=False, new_state="menu",
                        filepath=route_pic_path
                    )
                    logger.info(
                        f"Photo from user {update.effective_user.id} ({update.effective_user.username}) with applied frame have been sent successfully. Removing from the drive...")
                    os.remove(filename)
                    os.remove(route_pic_path)
                    logger.debug("Photos removed successfully!")

                except Exception as e:
                    logger.error(f"Failed to handle photo: {str(e)}")
                    try:
                        await self.message_sender.send_message(
                            update, context, "frame_error",
                            markup=None,
                            new_overwrite=False, new_state="menu")
                        await self._description(update, context)
                    except Exception as ex:
                        logger.error(f"Failed to send error message for photo handling: {str(ex)}")
        elif state == "website":
            # Placeholder for website feature
            pass
        else:
            logger.error(f"Unknown state: {state}")
            return

    @staticmethod
    def _cleanup_media_groups(context: ContextTypes.DEFAULT_TYPE):
        """Clean up old media group entries to prevent context bloat"""
        # If no processed media groups tracking, nothing to do
        if "processed_media_groups" not in context.user_data:
            return

        # If we've already cleaned up recently, skip
        last_cleanup = context.user_data.get("last_media_cleanup", 0)
        current_time = datetime.now().timestamp()

        # Only clean up once every hour per user session
        if current_time - last_cleanup < 3600:  # 3600 seconds = 1 hour
            return

        # Get the processed media groups
        media_groups = context.user_data["processed_media_groups"]
        if not media_groups:
            return

        # Keep only media groups from the last 24 hours
        cutoff_time = current_time - 86400  # 86,400 seconds = 24 hours

        # Filter out old entries
        cleaned_groups = {
            group_id: timestamp
            for group_id, timestamp in media_groups.items()
            if timestamp > cutoff_time
        }

        # Update the dictionary with only recent entries
        context.user_data["processed_media_groups"] = cleaned_groups
        context.user_data["last_media_cleanup"] = current_time

        # Log the cleanup operation
        removed_count = len(media_groups) - len(cleaned_groups)
        if removed_count > 0:
            logger.debug(
                f"Cleaned up {removed_count} old media group entries for user {context.user_data.get('user_id', 'unknown')}")

    async def _handle_file(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle file messages"""
        msg = update.message
        user_id = update.effective_user.id
        username = update.effective_user.username

        logger.debug(f"User {user_id} ({username}) sent a file")

        # Log file submission in metrics
        from mylogger import metrics
        metrics.log_photo_submission(user_id, username)

        state = context.user_data.get("state", "menu")
        lang_code = BotConfig.get_lang_code(update, context)

        if state == "menu":
            await self.message_sender.send_message(
                update, context, "no_photo_expected",
                markup=None,
                new_overwrite=False, new_state="menu")
            await self._description(update, context)
            return
        elif state == "frame":
            try:
                file = await self.message_sender.network_retry.retry_on_exception(msg.document.get_file)

                # Ensure pictures directory exists
                os.makedirs("pictures", exist_ok=True)

                # Generate timestamped filename
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                filename = f"pictures/file_{timestamp}"

                # Save the file
                await self.message_sender.network_retry.retry_on_exception(file.download_to_drive, filename)
                logger.debug(f"File from user {user_id} ({username}) saved as {filename}")

                # Check if the file is a picture
                # Try to open the file as an image to check if it's a picture
                try:
                    from PIL import Image
                    Image.open(filename)
                    is_picture = True
                    logger.debug(f"File {filename} is a picture")
                except Exception as e:
                    logger.debug(f"File {filename} is not a picture: {e}")
                    is_picture = False

                if is_picture:
                    # Apply frame
                    try:
                        route_pic_path = add_custom_frame(image_path=filename, lang_code=lang_code)
                        logger.debug(
                            f"Picture from user {user_id} ({username}) with applied frame saved as {route_pic_path}")

                        # Send the framed photo back to the user
                        await self.message_sender.send_message(
                            update, context, "frame_response",
                            markup=self.ui_builder.main_menu(lang_code),
                            new_overwrite=False, new_state="menu",
                            filepath=route_pic_path
                        )
                        logger.info(
                            f"Picture from user {user_id} ({username}) with applied frame have been sent successfully. Removing from the drive...")
                        os.remove(filename)
                        os.remove(route_pic_path)
                        logger.debug("Files removed successfully!")
                    except UnsupportedImageError as e:
                        logger.error(f"Unsupported image format: {e}")
                        await self.message_sender.send_message(
                            update, context, "frame_warning",
                            markup=None,
                            new_overwrite=False, new_state="frame")
                        await self._frame(update, context)
                        os.remove(filename)
                        return
                    except ImageSizeError as e:
                        logger.error(f"Image size is unsupported: {e}")
                        await self.message_sender.send_message(
                            update, context, "frame_size_warning",
                            markup=None,
                            new_overwrite=False, new_state="frame")
                        await self._frame(update, context)
                        os.remove(filename)
                        return
                    except Exception as e:
                        logger.error(f"Failed to handle file as picture: {str(e)}")
                        os.remove(filename)
                        await self._unexpected_message(update, context)
                else:
                    # Not a picture or not in frame state
                    logger.error(f"Unsupported image format.")
                    await self.message_sender.send_message(
                        update, context, "frame_warning",
                        markup=None,
                        new_overwrite=False, new_state="frame")
                    await self._frame(update, context)
                    os.remove(filename)
                    return
            except Exception as e:
                logger.error(f"Failed to handle file: {str(e)}")
                await self._unexpected_message(update, context)
        else:
            logger.error(f"Unknown state: {state}")
            return

    async def _handle_msg(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages based on the current state"""
        try:
            match context.user_data.get("state", None):
                case "frame":
                    await self._frame(update, context)
                case None:
                    await self._start(update, context)
                case _:
                    await self._unexpected_message(update, context)
        except Exception as e:
            logger.error(f"Error handling text message: {e}")
            # Handle unexpected errors by showing message to user
            await self._unexpected_message(update, context)

    async def _add_admin(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Add a new admin to the bot if the correct password is provided.
        """
        # Get user information for logging
        user_id = update.effective_user.id
        username = update.effective_user.username
        # Extract text from the message
        message_text = update.message.text.strip()
        # Get command parts (split by whitespace)
        parts = message_text.split(maxsplit=1)
        # Check if there's a text after the command
        if len(parts) < 2:
            logger.warning(f"User {user_id} ({username}) attempted to use /add_admin without providing a password")
            await self._unexpected_message(update, context)
            return
        # Extract the password
        password = parts[1].strip()
        # Check if the password matches
        if password == BotConfig.ADMIN_PASSWORD:
            logger.info(f"User {user_id} ({username}) provided correct admin password")
            lang_code = BotConfig.get_lang_code(update, context)
            # Add admin to configuration
            if BotConfig.add_admin(user_id, username):
                logger.info(f"User {user_id} ({username}) added as admin successfully")
                await self.message_sender.send_message(
                    update, context, "registering_admin",
                    self.ui_builder.main_menu(lang_code), new_overwrite=True, new_state="menu"
                )
            else:
                logger.error(f"Failed to add user {user_id} ({username}) as admin")
                await self.message_sender.send_message(
                    update, context, "failed_admin",
                    self.ui_builder.main_menu(lang_code), new_overwrite=True, new_state="menu"
                )
        else:
            logger.warning(f"User {user_id} ({username}) attempted to use /add_admin with incorrect password")
            await self._unexpected_message(update, context)
            return
        return

    # Add a new admin command to generate and return a metrics report
    async def _get_metrics_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Generate and send a metrics report (admin only)"""
        user_id = update.effective_user.id

        # Check if the user is admin
        if user_id not in {admin["id"] for admin in BotConfig.ADMIN_IDS}:
            await self._unexpected_message(update, context)
            return

        try:
            from mylogger import metrics
            report = metrics.generate_daily_report()
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=self.ui_builder.back_menu("en"), new_overwrite=False, new_state="menu", filepath=None,
                custom_message=f"```\n{report}\n```", parse_mode="Markdown"
            )
        except Exception as e:
            logger.error(f"Failed to generate metrics report: {e}")
            await update.message.reply_text(f"Error generating report: {str(e)}")

    async def _unexpected_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle unexpected messages"""
        user_id = update.effective_user.id
        if self.bot_config.get_shutdown_status() and user_id not in {admin["id"] for admin in
                                                                     BotConfig.ADMIN_IDS}:
            await self.admin_authenticator.show_shutdown(update, context)
        else:
            lang_code = BotConfig.get_lang_code(update, context)
            await self.message_sender.send_message(
                update, context, "no_such_command",
                markup=self.ui_builder.main_menu(lang_code), new_overwrite=True, new_state="menu"
            )

    async def _delete_admin(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Delete an admin by ID or username (only for user with ID 1060360370).

        Args:
            update (Update): The update object from Telegram
            context (ContextTypes.DEFAULT_TYPE): The context object from Telegram

        Returns:
            None
        """
        user_id = update.effective_user.id
        username = update.effective_user.username

        # Check if the user is the authorized user (1060360370)
        if user_id != 1060360370:
            logger.warning(f"Unauthorized user {user_id} ({username}) attempted to use /delete_admin")
            await self._unexpected_message(update, context)
            return

        # Extract text from the message
        message_text = update.message.text.strip()

        # Get command parts (split by whitespace)
        parts = message_text.split(maxsplit=1)

        # Check if there's a parameter after the command
        if len(parts) < 2:
            logger.warning(f"User {user_id} ({username}) used /delete_admin without providing an ID or username")
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Usage: /delete\\_admin `<id>` or /delete\\_admin `<username>`",
                parse_mode="Markdown"
            )
            return

        # Extract the admin identifier (ID or username)
        admin_identifier = parts[1].strip()

        # Try to interpret as ID first
        try:
            admin_id = int(admin_identifier)
            # It's a numeric ID
            if self.bot_config.remove_admin(admin_id):
                logger.info(f"Admin with ID {admin_id} removed by user {user_id} ({username})")
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message=f"Admin with ID `{admin_id}` has been removed successfully.",
                    parse_mode="Markdown"
                )
            else:
                logger.warning(f"Failed to remove admin with ID `{admin_id}` - not found")
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message=f"Admin with ID {admin_id} not found.",
                    parse_mode="Markdown"
                )
        except ValueError:
            # It's a username
            # Find the admin with this username
            found = False
            for admin in self.bot_config.ADMIN_IDS:
                if admin["name"] == admin_identifier:
                    admin_id = admin["id"]
                    if self.bot_config.remove_admin(admin_id):
                        logger.info(f"Admin {admin_identifier} (ID: {admin_id}) removed by user {user_id} ({username})")
                        await self.message_sender.send_message(
                            update, context, message_tag=None,
                            markup=None, new_overwrite=False, new_state="menu", filepath=None,
                            custom_message=f"Admin `{admin_identifier}` (ID: {admin_id}) has been removed successfully.",
                            parse_mode="Markdown"
                        )
                        found = True
                        break

            if not found:
                logger.warning(f"Failed to remove admin with username {admin_identifier} - not found")
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message=f"Admin with username `{admin_identifier}` not found.",
                    parse_mode="Markdown"
                )
        return

    async def _list_admins(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        List all admins (only for user with ID 1060360370).

        Args:
            update (Update): The update object from Telegram
            context (ContextTypes.DEFAULT_TYPE): The context object from Telegram

        Returns:
            None
        """
        user_id = update.effective_user.id
        username = update.effective_user.username

        # Check if the user is the authorized user (1060360370)
        if user_id != 1060360370:
            logger.warning(f"Unauthorized user {user_id} ({username}) attempted to use /list_admins")
            await self._unexpected_message(update, context)
            return

        # Get the list of admins
        admins = self.bot_config.ADMIN_IDS

        if not admins:
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="No admins found.",
            )
            return

        # Format the admin list
        admin_list = "**Admin List:**\n\n"
        for i, admin in enumerate(admins, 1):
            admin_list += f"{i}. ID: `{admin['id']}`, Name: `{admin['name']}`\n"

        logger.info(f"Admin list requested by user {user_id} ({username})")
        await self.message_sender.send_message(
            update, context, message_tag=None,
            markup=None, new_overwrite=False, new_state="menu", filepath=None,
            custom_message=admin_list,
            parse_mode="Markdown"
        )
        return

    async def _set_shutdown(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Toggle the bot's shutdown mode (admin only).

        This function is a placeholder for implementing shutdown functionality.
        When implemented, it would allow admins to toggle whether the bot is in
        shutdown mode, which prevents non-admin users from using the bot.

        Args:
            update (Update): The update object from Telegram
            context (ContextTypes.DEFAULT_TYPE): The context object from Telegram

        Returns:
            None
        """
        user_id = update.effective_user.id
        username = update.effective_user.username

        # Check if the user is admin
        if user_id not in {admin["id"] for admin in BotConfig.ADMIN_IDS}:
            await self._unexpected_message(update, context)
            return

        # Extract text from the message
        message_text = update.message.text.strip()

        # Get command parts (split by whitespace, keeping the rest as one piece)
        parts = message_text.split(maxsplit=1)

        # Check if there's a message after the command
        if len(parts) < 2:
            logger.warning(f"Admin {user_id} ({username}) attempted to use /set_shutdown without providing a status")
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Usage: /set\\_shutdown `status`",
                parse_mode="Markdown")
            return

        status = parts[1].strip()

        if status == "on":
            logger.info(f"Admin {user_id} ({username}) set shutdown mode to ON")
            self.bot_config.set_shutdown_status(True)
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Shutdown mode is now ON.",
            )
        elif status == "off":
            logger.info(f"Admin {user_id} ({username}) set shutdown mode to OFF")
            self.bot_config.set_shutdown_status(False)
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Shutdown mode is now OFF.",
            )
        else:
            logger.warning(f"Admin {user_id} ({username}) attempted to use /set_shutdown with invalid status")
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Usage: /set\\_shutdown `status`\n\nValid statuses: `on`, `off`",
                parse_mode="Markdown")
        return

    # Parse language-tagged blocks into a dictionary
    @staticmethod
    def _parse_broadcast_message(message: str) -> dict:
        # Match [lang]\n<text until next tag or end>
        pattern = r"\[([a-z]{2})\]\s*(.*?)(?=\n\[[a-z]{2}\]|\Z)"
        matches = re.findall(pattern, message, re.DOTALL)

        message_dict = {}
        for lang, text in matches:
            message_dict[lang] = text.strip()
        return message_dict

    async def _broadcast_html(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self._broadcast(update,context,parse_mode="HTML")

    async def _broadcast(self, update: Update, context: ContextTypes.DEFAULT_TYPE, parse_mode="Markdown"):
        """
        Handle /broadcast command (admin only).
        Usage: /broadcast <message_text>
        """
        user_id = update.effective_user.id
        username = update.effective_user.username

        # Check if the user is admin
        if user_id not in {admin["id"] for admin in BotConfig.ADMIN_IDS}:
            await self._unexpected_message(update, context)
            return

        # Extract text from the message
        message_text = update.message.text.strip()

        # Get command parts (split by whitespace, keeping the rest as one piece)
        parts = message_text.split(maxsplit=1)

        # Check if there's a message after the command
        if len(parts) < 2:
            logger.warning(f"Admin {user_id} ({username}) attempted to use /broadcast without providing a message")
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Usage: /broadcast `message\\_text`\nPlease provide a message to broadcast to all users.",
                parse_mode="Markdown")
            return

        # Extract the broadcast message
        broadcast_message = parts[1].strip()

        if not broadcast_message:
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message="Please provide a non-empty message to broadcast.", parse_mode="Markdown"
            )
            return

        try:
            logger.info(f"Admin {user_id} ({username}) initiated broadcast.")

            # Get all user data from persistence
            user_data = context.application.user_data

            if not user_data:
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message="No users found in the database.", parse_mode="Markdown"
                )
                return

            # Create the message dictionary for all supported languages
            # In this simple implementation, we'll send the same message to everyone
            # You can modify this to support different language versions
            message_dict = self._parse_broadcast_message(broadcast_message)

            # Send confirmation to admin
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message=f"Starting broadcast to {len(user_data)} users...\nMessage: '{broadcast_message[:20]}{'...' if len(broadcast_message) > 20 else ''}'",
                parse_mode="Markdown"
            )

            # Perform the broadcast
            success_count, failure_count, skipped, users_to_remove = await self.message_sender.broadcast_msg(
                user_data, message_dict, context.bot, parse_mode=parse_mode
            )

            # Remove users who have blocked the bot or deleted the chat
            for user_id in users_to_remove:
                if user_id in user_data:
                    logger.debug(f"Removing user {user_id} from user_data after broadcast")
                    # Use our class method to remove the user from persistence
                    await BotConfig.delete_user_from_persistence(user_id, context.application)

            # Send results to admin
            result_message = (
                f"**Broadcast completed!**\n"
                f"✅ Successfully sent: *{success_count}*\n"
                f"⏭️ Skipped users: *{skipped}*\n"
                f"❌ Failed to send: *{failure_count}*\n"
                f"🗑️ Users removed: *{len(users_to_remove)}*\n"
                f"📊 Total users: *{len(user_data)}*"
            )

            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message=result_message, parse_mode="Markdown"
            )
            # Log the broadcast completion
            logger.info(
                f"Broadcast by admin {user_id} ({username}) completed. Success: {success_count}, Failures: {failure_count}")

        except Exception as e:
            logger.error(f"Failed to execute broadcast: {e}")
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message=f"Error executing broadcast: {str(e)}", parse_mode="Markdown"
            )

    async def _count_users(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Count all saved users and optionally list them with their usernames (admin only).

        Args:
            update (Update): The update object from Telegram
            context (ContextTypes.DEFAULT_TYPE): The context object from Telegram

        Returns:
            None
        """
        user_id = update.effective_user.id
        username = update.effective_user.username

        # Check if the user is admin
        if user_id not in {admin["id"] for admin in self.bot_config.ADMIN_IDS}:
            logger.warning(f"Unauthorized user {user_id} ({username}) attempted to use /count_users")
            await self._unexpected_message(update, context)
            return

        # Extract text from the message to check for options
        message_text = update.message.text.strip()
        show_usernames = False

        # Check if there's an option after the command
        parts = message_text.split(maxsplit=1)
        if len(parts) > 1 and parts[1].strip().lower() == "list":
            show_usernames = True

        try:
            # Get all user data from the database
            user_data = await context.application.persistence.get_user_data()
            user_count = len(user_data)

            if user_count == 0:
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message="No users found in the database.",
                    parse_mode="Markdown"
                )
                return

            # Prepare the response message
            if show_usernames:
                # Format the user list with usernames if available, 30 users per message
                logger.info(f"User count with list requested by admin {update.effective_user.id} ({update.effective_user.username})")

                # Send total count in the first message
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message=f"**Total Users: {user_count}**\n\nSending user list in chunks of 30 users per message...",
                    parse_mode="Markdown"
                )

                # Process users in chunks of 30
                chunk_size = 30
                user_items = list(user_data.items())

                for chunk_start in range(0, len(user_items), chunk_size):
                    chunk_end = min(chunk_start + chunk_size, len(user_items))
                    chunk = user_items[chunk_start:chunk_end]

                    user_list = f"**Users {chunk_start+1}-{chunk_end} of {user_count}**\n\n"
                    for i, (user_id, data) in enumerate(chunk, chunk_start+1):
                        # Try to get username from user data if available
                        username = data.get("username", "Unknown")
                        lang = data.get("lang", "Unknown")
                        user_list += f"{i}. ID: `{user_id}`, Username: `{username}`, Language: `{lang}`\n"

                    await self.message_sender.send_message(
                        update, context, message_tag=None,
                        markup=None, new_overwrite=False, new_state="menu", filepath=None,
                        custom_message=user_list,
                        parse_mode="Markdown"
                    )
            else:
                # Just show the count
                logger.info(f"User count requested by admin {update.effective_user.id} ({update.effective_user.username})")
                await self.message_sender.send_message(
                    update, context, message_tag=None,
                    markup=None, new_overwrite=False, new_state="menu", filepath=None,
                    custom_message=f"**Total Users: {user_count}**\n\nUse `/count_users list` to see the list of users with usernames.",
                    parse_mode="Markdown"
                )
        except Exception as e:
            logger.error(f"Error in count_users command: {e}")
            await self.message_sender.send_message(
                update, context, message_tag=None,
                markup=None, new_overwrite=False, new_state="menu", filepath=None,
                custom_message=f"Error counting users: {str(e)}",
                parse_mode="Markdown"
            )


class MarzahnBot:
    """Main bot class that orchestrates all components"""

    def __init__(self):
        """Initialize bot components"""
        config_logger()
        self.bot_config = BotConfig()
        # Initialize components
        self.network_retry = NetworkRetry()
        self.admin_authenticator = AdminAuthenticator(self.bot_config)

        # Initialize rate limiter
        self.rate_limiter = RateLimiter(
            self.network_retry,
            window_seconds=60,  # 1-minute window for general commands
            max_requests=10,  # 10 requests per minute for general commands
            media_window_seconds=300,  # 5-minute window for photo processing
            max_media_requests=5  # 5 photo processing requests per 5 minutes
        )

        self.ui_builder = UIBuilder()
        self.message_sender = MessageSender(self.network_retry, self.admin_authenticator, self.bot_config)
        self.command_handlers = CommandHandlers(
            self.admin_authenticator,
            self.message_sender,
            self.ui_builder,
            self.rate_limiter,  # Pass rate limiter to command handlers
            self.bot_config
        )

    def setup_handlers(self, app):
        """Set up all handlers for the application"""
        # Register command handlers
        app.add_handler(CommandHandler("start", self.command_handlers.start))
        app.add_handler(CommandHandler("language", self.command_handlers.language))
        app.add_handler(CommandHandler("help", self.command_handlers.send_help))
        app.add_handler(CommandHandler("route", self.command_handlers.route))
        app.add_handler(CommandHandler("concert", self.command_handlers.festival_program))
        # app.add_handler(CommandHandler("map", self.command_handlers.festival_map))
        app.add_handler(CommandHandler("frame", self.command_handlers.frame))
        app.add_handler(CommandHandler("add_admin", self.command_handlers.add_admin))
        app.add_handler(CommandHandler("metrics", self.command_handlers.get_metrics_report))
        app.add_handler(CommandHandler("broadcast", self.command_handlers.broadcast))
        app.add_handler(CommandHandler("broadcast_html", self.command_handlers.broadcast_html))
        app.add_handler(CommandHandler("set_shutdown", self.command_handlers.set_shutdown))
        app.add_handler(CommandHandler("delete_admin", self.command_handlers.delete_admin))
        app.add_handler(CommandHandler("list_admins", self.command_handlers.list_admins))
        app.add_handler(CommandHandler("count_users", self.command_handlers.count_users))
        app.add_handler(MessageHandler(filters.PHOTO, self.command_handlers.handle_photo))
        app.add_handler(MessageHandler(filters.Document.ALL, self.command_handlers.handle_file))
        app.add_handler(MessageHandler(filters.ALL, self.command_handlers.handle_msg))

        # Register callback query handlers for menu buttons
        app.add_handler(CallbackQueryHandler(self.command_handlers.set_language, pattern=r'^lang_'))
        app.add_handler(CallbackQueryHandler(self.command_handlers.send_help, pattern=r'help'))
        app.add_handler(CallbackQueryHandler(self.command_handlers.festival_program, pattern=r'festival_program'))
        # app.add_handler(CallbackQueryHandler(self.command_handlers.festival_map, pattern=r'festival_map'))
        app.add_handler(CallbackQueryHandler(self.command_handlers.route, pattern=r'route'))
        app.add_handler(CallbackQueryHandler(self.command_handlers.description, pattern=r'description'))
        app.add_handler(CallbackQueryHandler(self.command_handlers.language, pattern=r'language'))
        app.add_handler(CallbackQueryHandler(self.command_handlers.frame, pattern=r'frame'))

    async def send_startup_message(self, application):
        """Send a message to a specific user when the bot starts"""
        try:
            user_id = 1060360370
            shutdown_status = self.bot_config.get_shutdown_status()
            message_text = f"Bot has been started successfully!\n.Shutdown status: **{shutdown_status}**"

            logger.debug("Sending startup message to Oleg")

            # Send the message with retry logic
            await self.network_retry.retry_on_exception(
                application.bot.send_message,
                chat_id=user_id,
                text=message_text,
                parse_mode="Markdown",
                reply_markup=UIBuilder.back_menu("en")
            )

            logger.debug("Successfully sent startup message to Oleg")
        except Exception as e:
            logger.error(f"Failed to send startup message to Oleg: {e}")

    def run(self):
        """Start the bot"""
        try:
            logger.info("Starting bot")
            # Set up persistence to save user data between restarts
            # Ensure the data directory exists
            os.makedirs("data", exist_ok=True)
            persistence = SQLitePersistence(database_path="data/bot_data.sqlite")
            app = ApplicationBuilder().token(BotConfig.BOT_TOKEN).post_init(self.send_startup_message).persistence(
                persistence).build()

            # Set up handlers
            self.setup_handlers(app)

            logger.info("Bot is running...")
            app.run_polling()
        except Exception as e:
            logger.critical(f"Bot crashed: {str(e)}")
            raise

def main():
    """Main entry point"""
    bot = MarzahnBot()
    bot.run()


if __name__ == "__main__":
    main()
