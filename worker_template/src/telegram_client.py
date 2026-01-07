"""
Telegram bot client for sending messages.
Provides async message sending with rate limit handling.
Supports multiple bots: regular, premium, and ticker-only.
"""

import asyncio
import logging
from typing import Optional
from telegram import Bot
from telegram.error import TelegramError, RetryAfter

logger = logging.getLogger(__name__)


class TelegramClient:
    """
    Async Telegram client that routes messages to different bots.
    - Regular alerts → Regular bot
    - Premium alerts → Premium bot
    - Ticker-only alerts → Ticker bot
    """
    
    def __init__(
        self,
        regular_bot_token: str,
        regular_chat_id: str,
        premium_bot_token: str,
        premium_chat_id: str,
        ticker_bot_token: Optional[str] = None,
        ticker_chat_id: Optional[str] = None,
    ):
        """
        Initialize the Telegram client with multiple bots.
        
        Args:
            regular_bot_token: Bot token for regular (non-premium) alerts.
            regular_chat_id: Chat ID for regular alerts.
            premium_bot_token: Bot token for premium alerts.
            premium_chat_id: Chat ID for premium alerts.
            ticker_bot_token: Optional bot token for ticker-only alerts.
            ticker_chat_id: Optional chat ID for ticker-only alerts.
        """
        self._regular_bot = Bot(token=regular_bot_token)
        self._regular_chat_id = regular_chat_id
        self._premium_bot = Bot(token=premium_bot_token)
        self._premium_chat_id = premium_chat_id
        
        # Ticker bot is optional
        self._ticker_bot = None
        self._ticker_chat_id = None
        if ticker_bot_token and ticker_chat_id:
            self._ticker_bot = Bot(token=ticker_bot_token)
            self._ticker_chat_id = ticker_chat_id
    
    async def send_message(
        self,
        text: str,
        is_premium: bool = False,
        use_ticker_bot: bool = False,
    ) -> bool:
        """
        Send a plain text message to the appropriate bot/chat.
        
        Args:
            text: Message text to send.
            is_premium: If True, send via premium bot.
            use_ticker_bot: If True, send via ticker bot (overrides is_premium).
            
        Returns:
            True if message was sent successfully, False otherwise.
        """
        if use_ticker_bot:
            if not self._ticker_bot:
                logger.warning("Ticker bot not configured, skipping message")
                return False
            bot = self._ticker_bot
            chat_id = self._ticker_chat_id
            channel_type = "TICKER"
        elif is_premium:
            bot = self._premium_bot
            chat_id = self._premium_chat_id
            channel_type = "PREMIUM"
        else:
            bot = self._regular_bot
            chat_id = self._regular_chat_id
            channel_type = "regular"
        
        try:
            await bot.send_message(
                chat_id=chat_id,
                text=text,
                # No parse_mode - plain text only as per requirements
            )
            logger.debug(f"Sent {channel_type} message to Telegram: {text[:50]}...")
            return True
            
        except RetryAfter as e:
            # Rate limited - wait and retry
            logger.warning(f"Rate limited ({channel_type}), waiting {e.retry_after} seconds")
            await asyncio.sleep(e.retry_after)
            return await self.send_message(text, is_premium, use_ticker_bot)
            
        except TelegramError as e:
            logger.error(f"Telegram error ({channel_type}): {e}")
            return False
            
        except Exception as e:
            logger.error(f"Unexpected error sending to Telegram ({channel_type}): {e}")
            return False
    
    async def test_connection(self) -> bool:
        """
        Test all Telegram bot connections.
        
        Returns:
            True if all configured connections are successful.
        """
        try:
            regular_me = await self._regular_bot.get_me()
            logger.info(f"Connected to regular Telegram bot: @{regular_me.username}")
            
            premium_me = await self._premium_bot.get_me()
            logger.info(f"Connected to premium Telegram bot: @{premium_me.username}")
            
            if self._ticker_bot:
                ticker_me = await self._ticker_bot.get_me()
                logger.info(f"Connected to ticker Telegram bot: @{ticker_me.username}")
            
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Telegram: {e}")
            return False
