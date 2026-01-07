"""
Discord client with real-time message event listener.
Forwards messages to processor and then to Telegram.
Uses discord.py-self for user token support.

Supports multiple channel types:
- Alert channels: Premium/Regular routing based on ticker
- Ticker channels: Only forward messages containing tickers
"""

import logging
import discord
from discord import Message

from .config import Config
from .message_processor import (
    extract_tickers,
    clean_message,
    is_premium,
    format_telegram_message,
)
from .telegram_client import TelegramClient
from .idempotency import IdempotencyCache
from .market_data import MarketDataService
from .ai_analyzer import AIAnalyzer
from .feedback_logger import FeedbackLogger

logger = logging.getLogger(__name__)


class DiscordAlertClient(discord.Client):
    """
    Discord client that listens to messages and forwards alerts to Telegram.
    Works with user tokens (self-bot) for monitoring channels without admin access.
    
    Supports two routing modes:
    - Alert channels: Premium tickers → Premium bot, others → Regular bot
    - Ticker channels: Only messages with tickers → Ticker bot
    
    ⚠️ Note: Using user tokens (self-bots) violates Discord's Terms of Service.
    Use at your own risk - your account may be banned.
    """
    
    def __init__(
        self,
        config: Config,
        telegram_client: TelegramClient,
        premium_tickers: set,
        idempotency_cache: IdempotencyCache,
    ):
        """
        Initialize the Discord client.
        
        Args:
            config: Application configuration.
            telegram_client: Telegram client for sending messages.
            premium_tickers: Set of premium ticker symbols.
            idempotency_cache: Cache for preventing duplicate messages.
        """
        # discord.py-self doesn't require intents for user tokens
        super().__init__()
        
        self._config = config
        self._telegram = telegram_client
        self._premium_tickers = premium_tickers
        self._idempotency = idempotency_cache
        
        # Initialize Enrichment Services
        self._market_data = MarketDataService()
        self._ai_analyzer = AIAnalyzer(config.deepseek_api_key)
    
    async def on_ready(self):
        """Called when the bot has connected to Discord."""
        logger.info(f"Connected to Discord as {self.user}")
        
        if self._config.alert_channel_ids:
            logger.info(f"Alert channels (premium/regular): {self._config.alert_channel_ids}")
        
        if self._config.ticker_channel_ids:
            logger.info(f"Ticker channels (ticker-only filter): {self._config.ticker_channel_ids}")
            
        if self._config.vip_user_ids:
            logger.info(f"VIP users (always premium): {self._config.vip_user_ids}")
        
        if not self._config.alert_channel_ids and not self._config.ticker_channel_ids:
            logger.warning("No channels configured! Add channel IDs to .env")
        
        if self._config.enable_enrichment:
            logger.info("✨ AI Enrichment Enabled (Gemini + Market Data)")
        else:
            logger.info("AI Enrichment Disabled")
        
        logger.info(f"Premium tickers loaded: {len(self._premium_tickers)}")
    
    async def on_message(self, message: Message):
        """
        Handle incoming Discord messages in real-time.
        
        Args:
            message: Discord message event.
        """
        import os
        from datetime import datetime
        
        # Ignore bot's own messages
        if message.author == self.user:
            return
        
        pid = os.getpid()
        ts = datetime.now().strftime("%H:%M:%S.%f")
        logger.info(f"[Process:{pid} Time:{ts}] MsgID:{message.id} Author:{message.author.id} Channel:{message.channel.id} Content: {message.content[:30]}...")
        
        channel_id = message.channel.id
        author_id = message.author.id
        
        # Check if message is from a VIP user (routes to premium bot)
        is_vip_user = author_id in self._config.vip_user_ids
        
        # Determine which type of channel this is
        is_alert_channel = channel_id in self._config.alert_channel_ids
        is_ticker_channel = channel_id in self._config.ticker_channel_ids
        
        # Skip if not in any monitored channel AND not from VIP user
        if not is_alert_channel and not is_ticker_channel and not is_vip_user:
            return
        
        # Check idempotency - skip if already processed
        if not self._idempotency.check_and_add(message.id):
            logger.info(f"[Process:{pid}] ⚠️ Skipping duplicate message ID: {message.id} (Idempotency Hit)")
            return
        
        logger.info(f"[Process:{pid}] Processing new message ID: {message.id}")
        
        # Get message content
        content = message.content
        
        # Ignore messages with no text content (images/attachments only)
        if not content or not content.strip():
            logger.debug(f"Skipping message with no text content: {message.id}")
            return
        
        # Process based on source type
        try:
            # VIP users always go to premium bot (highest priority)
            if is_vip_user:
                logger.info(f"[Process:{pid}] Routing MSG:{message.id} as VIP")
                await self._process_vip_user_message(content, message.id, message.author.name)
            elif is_ticker_channel:
                logger.info(f"[Process:{pid}] Routing MSG:{message.id} as TICKER")
                await self._process_ticker_channel_message(content, message.id)
            elif is_alert_channel:
                logger.info(f"[Process:{pid}] Routing MSG:{message.id} as ALERT")
                await self._process_alert_channel_message(content, message.id)
                
        except Exception as e:
            logger.error(f"Error processing message {message.id}: {e}")
            logger.exception("Full traceback:")

    async def _enrich_message_content(self, content: str, tickers: list) -> str:
        """
        Enrich message with market data and AI analysis.
        ZERO-HALLUCINATION: Uses N/A for missing data, never estimates.
        """
        if not self._config.enable_enrichment or not tickers:
            return content
            
        # Analyze primary ticker (first one found)
        ticker = tickers[0]
        logger.info(f"Enriching alert for {ticker}...")
        
        # 1. Fetch Market Data
        metrics = await self._market_data.get_enrichment_data(ticker)
        if not metrics:
            return content
            
        # 2. Get AI Judgment
        ai_judgment = await self._ai_analyzer.analyze_flow(ticker, content, metrics)
        
        # 3. Format Output Block (NEW SPECIFICATION)
        # RS SKIPPED - not meaningful with daily data
        enrichment_block = (
            f"\n\n"
            f"VWAP: {metrics.get('vwap', 'N/A')}\n"
            f"ATR: {metrics.get('atr', 'N/A')}\n"
            f"RSI (14): {metrics.get('rsi', 'N/A')}\n\n"
            f"AI Flow Verdict:\n"
            f"{ai_judgment}"
        )
        
        return content + enrichment_block

    async def _process_alert_channel_message(self, content: str, message_id: int):
        """
        Process message from alert channel (premium/regular routing).
        """
        # Extract tickers and determine premium status
        tickers = extract_tickers(content)
        is_premium_msg = is_premium(tickers, self._premium_tickers)
        
        # Clean the message
        cleaned = clean_message(content)
        
        # Enrich with AI/Market Data (if enabled)
        enriched = await self._enrich_message_content(cleaned, tickers)
        
        formatted = format_telegram_message(enriched, is_premium_msg)
        
        # Only forward if there's content after processing
        if formatted.strip():
            channel_type = "PREMIUM" if is_premium_msg else "regular"
            logger.info(f"[Alert] Forwarding ({channel_type}): {formatted[:80]}...")
            await self._telegram.send_message(formatted, is_premium=is_premium_msg)
        else:
            logger.debug(f"Skipping empty processed message: {message_id}")
    
    async def _process_vip_user_message(self, content: str, message_id: int, author_name: str):
        """
        Process message from VIP user (always goes to premium bot with ⭐).
        """
        tickers = extract_tickers(content)
        
        # Clean message
        cleaned = clean_message(content)
        
        # Enrich with AI/Market Data (if enabled)
        enriched = await self._enrich_message_content(cleaned, tickers)
        
        formatted = format_telegram_message(enriched, is_premium_msg=True)
        
        # Only forward if there's content after processing
        if formatted.strip():
            logger.info(f"[VIP:{author_name}] Forwarding: {formatted[:80]}...")
            await self._telegram.send_message(formatted, is_premium=True)
        else:
            logger.debug(f"Skipping empty VIP message: {message_id}")
    
    async def on_reaction_add(self, reaction, user):
        """
        Handle reactions for the Data Flywheel.
        Logs ✅ and ❌ reactions on bot messages to build a preference dataset.
        """
        if user == self.user:
            return
            
        # Only care about specific feedback emojis
        if str(reaction.emoji) not in ["✅", "❌", "⚠️"]:
            return
            
        # We can only log distinct messages we actually have the content for.
        try:
            message = reaction.message
            content = message.content
            if content:
                FeedbackLogger.log_reaction(
                    message_content=content,
                    reaction=str(reaction.emoji),
                    user=user.name,
                    channel=str(message.channel)
                )
        except Exception as e:
            logger.warning(f"Feedback log error: {e}")

    async def _process_ticker_channel_message(self, content: str, message_id: int):
        """
        Process message from ticker channel (only forward if contains ticker).
        Now supports AI ENRICHMENT (with rate limit fallback).
        """
        # Extract tickers - only forward if message contains at least one ticker
        tickers = extract_tickers(content)
        
        if not tickers:
            logger.debug(f"[Ticker] No tickers found, skipping: {message_id}")
            return
        
        # Clean the message
        cleaned = clean_message(content)
        
        # Enrich with AI/Market Data (if enabled)
        # Note: Ticker channel volume is high, so this might succeed or fail/skip based on rate limits
        enriched = await self._enrich_message_content(cleaned, tickers)
        
        # Only forward if there's content after processing
        if enriched.strip():
            logger.info(f"[Ticker] Forwarding (tickers: {tickers}): {enriched[:80]}...")
            await self._telegram.send_message(enriched, use_ticker_bot=True)
        else:
            logger.debug(f"Skipping empty processed message: {message_id}")
    
    async def on_error(self, event: str, *args, **kwargs):
        """Handle errors in event handlers."""
        logger.exception(f"Error in {event}")


from typing import Optional


def create_discord_client(
    config: Config,
    telegram_client: TelegramClient,
    premium_tickers: set,
    idempotency_cache: Optional[IdempotencyCache] = None,
) -> DiscordAlertClient:
    """
    Factory function to create a configured Discord client.
    
    Args:
        config: Application configuration.
        telegram_client: Telegram client for sending messages.
        premium_tickers: Set of premium ticker symbols.
        idempotency_cache: Optional cache (creates new if not provided).
        
    Returns:
        Configured DiscordAlertClient instance.
    """
    if idempotency_cache is None:
        idempotency_cache = IdempotencyCache()
    
    return DiscordAlertClient(
        config=config,
        telegram_client=telegram_client,
        premium_tickers=premium_tickers,
        idempotency_cache=idempotency_cache,
    )
