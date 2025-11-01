import os
import logging
from bot.bot import Bot
from bot.database import Database
from dotenv import load_dotenv

# Enable debug logging
logging.basicConfig(level=logging.INFO)

load_dotenv()

TTV_TOKEN = os.getenv("TTV_TOKEN")
TTV_CHANNEL = os.getenv("TTV_CHANNEL")

if not all([TTV_TOKEN, TTV_CHANNEL]):
    raise ValueError("TTV_TOKEN and TTV_CHANNEL must be set in a .env file")

db = Database("bot_data.db")
bot = Bot(
    token=TTV_TOKEN,
    prefix="$",
    initial_channels=[TTV_CHANNEL],
    db=db,
)

# Load cogs
for filename in os.listdir("./bot/cogs"):
    if filename.endswith(".py") and not filename.startswith("__"):
        bot.load_module(f"bot.cogs.{filename[:-3]}")

if __name__ == "__main__":
    bot.run()

