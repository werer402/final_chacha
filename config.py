import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
BITRIX_WEBHOOK = os.getenv("BITRIX_WEBHOOK")