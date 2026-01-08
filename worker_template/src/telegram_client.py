import asyncio
import logging
from telegram import Bot
from telegram.error import TelegramError, RetryAfter

logger = logging.getLogger(__name__)

class TelegramClient:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot = Bot(token=bot_token)
        self.chat_id = chat_id

    async def send_message(self, text: str) -> bool:
        try:
            await self.bot.send_message(chat_id=self.chat_id, text=text)
            return True
        except RetryAfter as e:
            logger.warning(f"Rate limited, sleeping {e.retry_after}s")
            await asyncio.sleep(e.retry_after)
            return await self.send_message(text)
        except Exception as e:
            logger.error(f"Telegram error: {e}")
            return False

    async def test_connection(self) -> bool:
        try:
            me = await self.bot.get_me()
            logger.info(f"Connected to Telegram: @{me.username}")
            return True
        except Exception as e:
            logger.error(f"Telegram connect failed: {e}")
            return False
