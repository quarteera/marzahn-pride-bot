# Marzahn Pride Bot

A multilingual Telegram bot designed to assist participants of the Marzahn Pride event in Berlin, providing information about the event route, program, safety information, and more in multiple languages (English, German, Russian, and Ukrainian).

<div align="center">
  
![Marzahn Pride](https://img.shields.io/badge/Marzahn-Pride_2025-ff69b4)
![Languages](https://img.shields.io/badge/Languages-4-brightgreen)
![Python](https://img.shields.io/badge/Python-3.9+-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)
  
</div>

## Features

- 🌐 **Multilingual Support**: Available in English 🇬🇧, German 🇩🇪, Russian 🇷🇺, and Ukrainian 🇺🇦
- 🗺️ **Event Route Information**: Interactive map and detailed schedule
- 🎤 **Festival Details**: Information about the street festival, performances, and activities
- 🆘 **Safety Information**: Emergency contacts and important safety details
- ❤️‍🔥 **Donation Support**: Direct link to support the event organizers
- 🔄 **Persistent User Settings**: Remembers user language preferences

## Screenshots

<!-- Insert screenshots of your bot in action here -->

## Installation

### Prerequisites

- Python 3.9+
- A Telegram Bot Token (obtained from [@BotFather](https://t.me/BotFather))

### Setup

1. Clone the repository:

```bash
git clone https://github.com/yourusername/marzahn-pride-bot.git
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

4. Create the resources and logs directories:

```bash
mkdir -p resources logs
```

5. Create a `secrets.env` file in the resources directory:

```bash
echo "BOT_TOKEN=your_telegram_bot_token" > resources/secrets.env
```

6. Add the required images to the resources directory:
   - `marzahn-route-map.jpg` - Map showing the pride parade route
   - `festival_map.png` - Map of the festival location
   - `help_map.png` - Map with toilets, water sources, and first aid stations

## Running the Bot

Run the bot with the following command:

```bash
python bot.py
```

For production deployment, consider using a process manager like systemd or supervisor.

### Systemd Service Example

Create a systemd service file `/etc/systemd/system/marzahn-pride-bot.service`:

```ini
[Unit]
Description=Marzahn Pride Telegram Bot
After=network.target

[Service]
User=yourusername
WorkingDirectory=/path/to/marzahn-pride-bot
ExecStart=/path/to/marzahn-pride-bot/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl enable marzahn-pride-bot
sudo systemctl start marzahn-pride-bot
```

## Bot Commands and Features

The bot supports the following commands:

- `/start` - Begin interaction with the bot and select a language
- `/language` - Change the current language
- `/help` - Get safety information and emergency contacts
- `/route` - View the pride parade route and schedule
- `/festival` - Get information about the street festival

## Project Structure

```
marzahn-pride-bot/
├── bot.py               # Main bot implementation
├── i18n.py              # Translations for multiple languages
├── mylogger.py          # Logging configuration
├── requirements.txt     # Python dependencies
├── logs/                # Log files directory
└── resources/           # Resource files
    ├── secrets.env      # Environment variables (with bot token)
    ├── marzahn-route-map.jpg
    ├── festival_map.png
    └── help_map.png
```

## Error Handling and Resilience

The bot implements:

- Exponential backoff for network-related errors
- Comprehensive logging with separate files for different severity levels
- Automatic log rotation and compression
- Graceful shutdown handling

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Special thanks to the Marzahn Pride organizers
- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) library
