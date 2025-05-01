import pickle
import asyncio
from telegram import Bot
from telegram.error import TelegramError
from dotenv import load_dotenv
import os

async def broadcast(data):
    # Access user_data
    user_data = data.get("user_data", {})
    bot = Bot(token=BOT_TOKEN)
    # Print all user IDs
#    for user_id in user_data:
    for user_id in {125559575, 1060360370, 133786590}:
        print(f"User ID: {user_id}")
        #print(user_data[user_id]["lang"])
        try:
            await bot.send_message(chat_id=user_id, text="This is a broadcast message!")
            print(f"Sent message to {user_id}")
            await asyncio.sleep(0.1)  # small delay to avoid hitting rate limits
        except TelegramError as e:
            print(f"Failed to send message to {user_id}: {e}")

# Load environment variables from secrets file
load_dotenv(dotenv_path="./resources/secrets.env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
DEFAULT_LANGUAGE = "en"

# Load the persisted data
with open("bot_data.pkl", "rb") as f:
    data = pickle.load(f)

if __name__ == "__main__":
    asyncio.run(broadcast(data))