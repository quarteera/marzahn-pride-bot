import atexit
import gzip
import logging
import os
import shutil
import signal
import sys
from logging.handlers import TimedRotatingFileHandler

logger = logging.getLogger("Marzahn-Pride-Bot")

def log_config():
    global logger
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
        when="d",  # rotate daily
        interval=1,  # every day
        backupCount=5  # keep 5 old logs
    )
    warning_handler.setLevel(logging.WARNING)  # Only WARNING and above
    warning_handler.setFormatter(log_formatter)
    warning_handler.rotator = compress_rotated_log
    # 2. INFO level handler
    info_log_path = os.path.join(log_dir, "bot_info.log")
    info_handler = TimedRotatingFileHandler(
        info_log_path,
        when="d",  # rotate daily
        interval=1,  # every day
        backupCount=5  # keep 5 old logs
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


def log_termination_config():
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
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # Terminal termination
