# Marzahn Pride Bot

A Telegram bot for the Marzahn Pride event, providing information, maps, and photo framing functionality.

## Description

This bot helps users stay informed about everything related to Marzahn Pride:
- Event program and schedule
- Route maps and information
- Photo framing with pride-themed frames
- Multi-language support (English, German, Russian, Ukrainian)

## Features

- **Multi-language Support**: Users can select their preferred language
- **Event Information**: Access to event details, routes, and festival information
- **Photo Framing**: Apply custom pride-themed frames to user photos
- **Admin Controls**: Special commands for administrators
- **Metrics Tracking**: Track user engagement and command usage

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- Telegram Bot Token (from BotFather)
- Required Python packages (see requirements.txt)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/your-username/marzahn-pride-bot.git
   cd marzahn-pride-bot
   ```

2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `resources/secrets.env` file with your configuration:
   ```
   BOT_TOKEN=your_telegram_bot_token
   ADMIN_PASSWORD=your_admin_password
   LOG_SERVER_URL=your_log_server_url (optional)
   WRITE_TOKEN=your_log_write_token (optional)
   ```

5. Create necessary directories:
   ```bash
   mkdir -p logs metrics pictures data
   ```

6. Run the bot:
   ```bash
   python bot.py
   ```

## Bot Commands

### User Commands

- `/start` - Start the bot and get the main menu
- `/language` - Change the language
- `/help` - Get help information
- `/route` - View the pride route map
- `/festival` - View the festival map
- `/frame` - Apply a pride frame to a photo

### Admin Commands

- `/add_admin <password>` - Add yourself as an admin using the admin password
- `/metrics` - Generate and view a metrics report (admin only)

## Usage Examples

### Changing Language

1. Send `/language` command
2. Select your preferred language from the menu

### Applying a Frame to a Photo

1. Send `/frame` command
2. Send a photo to the bot
3. The bot will apply a pride-themed frame and return the framed photo

### Getting Route Information

1. Send `/route` command
2. View the route map and information

## Project Structure

- `bot.py` - Main bot file with command handlers
- `add_frame.py` - Functions for adding frames to photos
- `db.py` - SQLite persistence implementation for storing user data
- `i18n.py` - Internationalization data
- `mylogger.py` - Logging and metrics tracking
- `translation_extractor.py` - Utility for extracting translations
- `resources/` - Contains frames, maps, and configuration
- `logs/` - Log files
- `metrics/` - Metrics data
- `pictures/` - Temporary storage for user photos
- `data/` - Database and configuration files
- `docs/` - Sphinx documentation

## Database and Persistence

The bot uses SQLite for persistence, storing user data between restarts. The database implementation has been optimized to only store user data, as other data types (chat data, bot data, callback data, conversations) are not used in this bot.

### Database Structure

The database contains a single table:

- `user_data`: Stores user preferences and state
  - `user_id` (INTEGER): Primary key, the Telegram user ID
  - `data` (TEXT): JSON-encoded user data including language preference, state, etc.


## Documentation

The project uses Sphinx for documentation. To build the documentation:

1. Make sure you have installed the required packages:
   ```bash
   pip install -r requirements.txt
   ```

2. Navigate to the docs directory:
   ```bash
   cd docs
   ```

3. Build the HTML documentation:
   ```bash
   make html
   ```

4. The generated documentation will be available in `docs/_build/html/index.html`

You can also generate PDF documentation (requires LaTeX):
   ```bash
   make latexpdf
   ```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
