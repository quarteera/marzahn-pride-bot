"""
Logging and metrics tracking module for the Marzahn Pride Bot.

This module provides comprehensive logging functionality with multiple handlers,
including file-based logging with rotation, console output, and remote HTTP logging.
It also includes a metrics tracking system to monitor user engagement and bot usage.

The module defines two main classes:
- RemoteHTTPLogHandler: A logging handler that forwards logs to a remote HTTP endpoint
- UserMetricsTracker: A class for tracking various user engagement metrics

Additionally, it provides a config_logger function to set up the logging system.
"""
import atexit
import gzip
import logging
import os
import shutil
import signal
import sys
import json
import time
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from collections import Counter
import requests
import threading

class RemoteHTTPLogHandler(logging.Handler):
    """
    A logging handler that forwards log records to a remote HTTP endpoint.
    """
    def __init__(self, endpoint_url: str, token: str, level=logging.NOTSET):
        super().__init__(level)
        self.endpoint_url = endpoint_url
        self.token = token
        self.active_threads = []
        self._lock = threading.Lock()

    def emit(self, record: logging.LogRecord):
        try:
            payload = {
                "timestamp": record.created,
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage()
            }
            headers = {
                "X-Log-Token": self.token,
                "Content-Type": "application/json"
            }
            # Send the log asynchronously to prevent blocking the main thread
            thread = threading.Thread(
                target=self._send_log,
                args=(payload, headers),
                daemon=False  # Changed to non-daemon so it can complete during shutdown
            )

            # Track the thread so we can wait for it during shutdown
            with self._lock:
                self.active_threads.append(thread)

            thread.start()
        except Exception:
            # If an error occurs during emission, fallback to logging the error locally
            self.handleError(record)

    def _send_log(self, payload: dict, headers: dict):
        current_thread = threading.current_thread()
        try:
            response = requests.post(
                self.endpoint_url,
                json=payload,
                headers=headers,
                timeout=3  # Adjust the timeout as needed
            )
            if response.status_code != 200:
                # Optionally log a warning if the remote server didn't accept the log
                logging.getLogger(__name__).warning(
                    f"Remote log send failed: {response.status_code} {response.text}"
                )
        except Exception as e:
            # Could not send the log – optionally log this error
            logging.getLogger(__name__).error(f"Error sending remote log: {e}")
        finally:
            # Remove this thread from active_threads when done
            with self._lock:
                if current_thread in self.active_threads:
                    self.active_threads.remove(current_thread)

    def wait_for_pending_logs(self, timeout=5):
        """
        Wait for all pending log sends to complete.

        Args:
            timeout (float): Maximum time to wait in seconds

        Returns:
            bool: True if all threads completed, False if timed out
        """
        start_time = datetime.now()
        max_wait = timeout

        while (datetime.now() - start_time).total_seconds() < max_wait:
            with self._lock:
                active_count = len(self.active_threads)
                if active_count == 0:
                    return True

                # Make a copy of active threads to avoid deadlock
                threads_to_join = self.active_threads.copy()

            # Join each thread with a short timeout to keep checking
            for thread in threads_to_join:
                thread.join(0.1)

            # Sleep a bit to avoid busy waiting
            time.sleep(0.1)

        # If we get here, we timed out
        with self._lock:
            remaining = len(self.active_threads)

        if remaining > 0:
            logging.getLogger(__name__).warning(f"Timed out waiting for {remaining} log messages to be sent")

        return remaining == 0

# Create the enhanced logger
logger = logging.getLogger("Marzahn-Pride-Bot")


# User engagement metrics storage
class UserMetricsTracker:
    """Class for tracking user engagement metrics"""

    def __init__(self, metrics_dir="metrics"):
        self.metrics_dir = metrics_dir
        self.daily_metrics_file = os.path.join(metrics_dir, f"daily_metrics_{datetime.now().strftime('%Y-%m-%d')}.json")
        self.active_sessions = {}  # {user_id: {"start_time": timestamp, "actions": []}}
        self.command_counts = Counter()
        self.feature_usage = Counter()
        self.language_usage = Counter()
        self.daily_users = set()
        self.new_users = set()
        self.photo_submissions = Counter()  # {user_id: count}
        self.session_durations = []  # List of session durations in seconds

        # Create a metrics directory if it doesn't exist
        os.makedirs(metrics_dir, exist_ok=True)

        # Load today's metrics if file exists
        self._load_daily_metrics()

        # Schedule daily metrics saving
        atexit.register(self.save_metrics)

    def _load_daily_metrics(self):
        """Load metrics from today's file if it exists"""
        if os.path.exists(self.daily_metrics_file):
            try:
                with open(self.daily_metrics_file, 'r') as f:
                    data = json.load(f)
                    self.command_counts = Counter(data.get('command_counts', {}))
                    self.feature_usage = Counter(data.get('feature_usage', {}))
                    self.language_usage = Counter(data.get('language_usage', {}))
                    self.daily_users = set(data.get('daily_users', []))
                    self.new_users = set(data.get('new_users', []))
                    self.photo_submissions = Counter(data.get('photo_submissions', {}))
                    self.session_durations = data.get('session_durations', [])
                    logger.info(f"Loaded daily metrics from {self.daily_metrics_file}")
            except Exception as e:
                logger.error(f"Failed to load daily metrics: {e}")

    def save_metrics(self):
        """Save current metrics to file"""
        try:
            # Close any active sessions
            #current_time = datetime.now().timestamp()
            for user_id, session in list(self.active_sessions.items()):
                self.end_session(user_id)

            metrics_data = {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'command_counts': dict(self.command_counts),
                'feature_usage': dict(self.feature_usage),
                'language_usage': dict(self.language_usage),
                'unique_users': len(self.daily_users),
                'daily_users': list(self.daily_users),
                'new_users': list(self.new_users),
                'photo_submissions': dict(self.photo_submissions),
                'session_durations': self.session_durations,
                'avg_session_duration': sum(self.session_durations) / len(
                    self.session_durations) if self.session_durations else 0
            }

            with open(self.daily_metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2)

            logger.info(f"Saved daily metrics to {self.daily_metrics_file}")
        except Exception as e:
            logger.error(f"Failed to save metrics: {e}")

    def start_session(self, user_id, username, is_new_user=False):
        """Record the start of a user session"""
        current_time = datetime.now().timestamp()

        # If already in a session, end it first
        if user_id in self.active_sessions:
            self.end_session(user_id)

        self.active_sessions[user_id] = {
            "start_time": current_time,
            "username": username,
            "actions": []
        }

        # Track unique daily users
        self.daily_users.add(user_id)

        # Track new users
        if is_new_user:
            self.new_users.add(user_id)
            logger.info(f"New user: {user_id} ({username})")

    def end_session(self, user_id):
        """End a user session and calculate duration"""
        if user_id in self.active_sessions:
            current_time = datetime.now().timestamp()
            session = self.active_sessions[user_id]
            duration = current_time - session["start_time"]

            # Only count if session was reasonably long (more than 5 seconds)
            if duration > 5:
                self.session_durations.append(duration)
                logger.info(
                    f"Session ended for user {user_id} ({session['username']}). Duration: {duration:.2f}s with {len(session['actions'])} actions")

            del self.active_sessions[user_id]

    def log_command(self, user_id, username, command):
        """Log command usage"""
        if user_id not in self.active_sessions:
            self.start_session(user_id, username)

        self.command_counts[command] += 1
        self.active_sessions[user_id]["actions"].append({
            "type": "command",
            "command": command,
            "timestamp": datetime.now().timestamp()
        })

    def log_callback(self, user_id, username, callback_data):
        """Log callback query usage"""
        if user_id not in self.active_sessions:
            self.start_session(user_id, username)

        self.feature_usage[callback_data] += 1
        self.active_sessions[user_id]["actions"].append({
            "type": "callback",
            "callback": callback_data,
            "timestamp": datetime.now().timestamp()
        })

    def log_language_choice(self, user_id, username, language):
        """Log language selection"""
        if user_id not in self.active_sessions:
            self.start_session(user_id, username)

        self.language_usage[language] += 1
        self.active_sessions[user_id]["actions"].append({
            "type": "language",
            "language": language,
            "timestamp": datetime.now().timestamp()
        })

    def log_photo_submission(self, user_id, username):
        """Log photo submission for framing"""
        if user_id not in self.active_sessions:
            self.start_session(user_id, username)

        self.photo_submissions[user_id] += 1
        self.active_sessions[user_id]["actions"].append({
            "type": "photo",
            "timestamp": datetime.now().timestamp()
        })

    def generate_daily_report(self):
        """Generate a report of today's metrics"""
        now = datetime.now()
        total_users = len(self.daily_users)
        new_users_count = len(self.new_users)
        total_commands = sum(self.command_counts.values())
        total_callbacks = sum(self.feature_usage.values())
        total_photos = sum(self.photo_submissions.values())

        report = f"Daily Report for {now.strftime('%Y-%m-%d')}\n"
        report += f"Total Users: {total_users} (New: {new_users_count})\n"
        report += f"Total Commands: {total_commands}\n"
        report += f"Total Button Clicks: {total_callbacks}\n"
        report += f"Total Photos Processed: {total_photos}\n"

        if self.session_durations:
            avg_duration = sum(self.session_durations) / len(self.session_durations)
            report += f"Average Session Duration: {avg_duration:.2f} seconds\n"

        # Most popular commands
        if self.command_counts:
            report += "\nTop Commands:\n"
            for cmd, count in self.command_counts.most_common(5):
                report += f"  {cmd}: {count}\n"

        # Most popular features
        if self.feature_usage:
            report += "\nTop Features:\n"
            for feature, count in self.feature_usage.most_common(5):
                report += f"  {feature}: {count}\n"

        # Language distribution
        if self.language_usage:
            total_lang = sum(self.language_usage.values())
            report += "\nLanguage Distribution:\n"
            for lang, count in self.language_usage.most_common():
                percentage = (count / total_lang) * 100 if total_lang > 0 else 0
                report += f"  {lang}: {count} ({percentage:.1f}%)\n"

        return report

    def log_error(self, user_id, username, error_type, details):
        """Log user-facing errors for analysis"""
        if user_id not in self.active_sessions:
            self.start_session(user_id, username)

        self.active_sessions[user_id]["actions"].append({
            "type": "error",
            "error_type": error_type,
            "details": details,
            "timestamp": datetime.now().timestamp()
        })
        logger.error(f"User {user_id} ({username}) experienced {error_type}: {details}")


# Global metrics tracker instance
metrics = UserMetricsTracker()


def config_logger():
    """
    Configure the logging system for the bot.

    This function sets up multiple log handlers:
    - WARNING level handler for important warnings and errors
    - DEBUG level handler for detailed debugging information
    - INFO level handler for general information
    - Console handler for terminal output
    - Remote HTTP handler for sending logs to a remote server

    It also configures automatic log rotation, compression, and shutdown handlers
    to ensure logs are properly saved when the bot exits.

    Returns:
        None
    """
    global logger, metrics
    # Configure logging
    # Set the logger to the lowest level you want to capture (DEBUG)
    logger.setLevel(logging.DEBUG)
    # Base log directory
    log_dir = "logs"

    # Create directories if they don't exist
    os.makedirs(log_dir, exist_ok=True)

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

    # 2. DEBUG level handler
    debug_log_path = os.path.join(log_dir, "bot_debug.log")
    debug_handler = TimedRotatingFileHandler(
        debug_log_path,
        when="d",  # rotate daily
        interval=1,  # every day
        backupCount=5  # keep 5 old logs
    )
    debug_handler.setLevel(logging.DEBUG)  # DEBUG and above
    debug_handler.setFormatter(log_formatter)
    debug_handler.rotator = compress_rotated_log

    # 3. Console handler (keeping this from your original config)
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG)
    stream_handler.setFormatter(log_formatter)

    # 4. Remote HTTP log handler
    remote_handler = RemoteHTTPLogHandler(os.getenv("LOG_SERVER_URL"), os.getenv("WRITE_TOKEN"))
    remote_handler.setLevel(logging.INFO)
    remote_handler.setFormatter(log_formatter)

    # Add all handlers to logger
    logger.addHandler(warning_handler)
    logger.addHandler(debug_handler)
    logger.addHandler(stream_handler)
    logger.addHandler(remote_handler)

    # Register shutdown handlers to log when the bot is turned off
    def shutdown_handler():
        logger.info("Bot is turning off...")

        # Generate and log final metrics report
        if metrics:
            daily_report = metrics.generate_daily_report()
            logger.info(f"Daily metrics report:\n{daily_report}")
            metrics.save_metrics()

        # Ensure logs are flushed
        for handler in logger.handlers:
            handler.flush()

        # Log that we're waiting for remote logs to be sent
        logger.info("Waiting for pending remote logs to be sent...")

        # Wait for any pending remote logs to be sent
        remote_handlers = [h for h in logger.handlers if isinstance(h, RemoteHTTPLogHandler)]
        for remote_handler in remote_handlers:
            remote_handler.wait_for_pending_logs(timeout=10)  # Wait up to 10 seconds for logs to be sent

        logger.info("Bot shutdown complete")

    # Register the function to be called on normal program termination
    atexit.register(shutdown_handler)

    # Register signal handlers for common termination signals
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        sys.exit(0)  # This will trigger the atexit handlers

    # Register for common termination signals
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # Terminal termination

    logger.info("Logger and metrics system initialized")

    # Setup automatic daily report generation
    def schedule_daily_report():
        if metrics:
            daily_report = metrics.generate_daily_report()
            report_path = os.path.join(metrics.metrics_dir, f"report_{datetime.now().strftime('%Y-%m-%d')}.txt")

            try:
                with open(report_path, 'w') as f:
                    f.write(daily_report)
                logger.info(f"Daily report generated and saved to {report_path}")
            except Exception as e:
                logger.error(f"Failed to save daily report: {e}")

    # Register daily report generation at shutdown
    atexit.register(schedule_daily_report)
