#!/usr/bin/env python3
import asyncio
import logging
import sys
import os

# Add current dir to path so src imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import load_config
from src.premium_tickers import load_premium_tickers
from src.telegram_client import TelegramClient
from src.discord_client import create_discord_client
from src.idempotency import IdempotencyCache

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

async def main():
    """Main entry point for the relay application."""
    logger.info("Starting Worker Process")
    
    # Load configuration (from ENV injected by WorkerManager)
    try:
        config = load_config()
        logger.info("Configuration loaded successfully")
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        # Don't exit immediately, maybe retry or wait? 
        # But for worker, exiting is probably best so Manager sees it as stopped.
        sys.exit(1)
    
    # Initialize components (Same as original main.py)
    # We might need to mock/stub premium_tickers.txt if it's not present
    premium_tickers_path = os.path.join(os.path.dirname(__file__), "src", "premium_tickers.txt")
    if os.path.exists(premium_tickers_path):
        premium_tickers = load_premium_tickers(premium_tickers_path)
    else:
        premium_tickers = set()

    telegram = TelegramClient(
        regular_bot_token=config.telegram_regular_bot_token,
        regular_chat_id=config.telegram_regular_chat_id,
        premium_bot_token=config.telegram_premium_bot_token,
        premium_chat_id=config.telegram_premium_chat_id,
        ticker_bot_token=config.telegram_ticker_bot_token or None,
        ticker_chat_id=config.telegram_ticker_chat_id or None,
    )
    
    if not await telegram.test_connection():
        logger.error("Failed to connect to Telegram.")
        sys.exit(1)
        
    idempotency = IdempotencyCache(max_size=10000)
    
    discord_client = create_discord_client(
        config=config,
        telegram_client=telegram,
        premium_tickers=premium_tickers,
        idempotency_cache=idempotency,
    )
    
    try:
        logger.info("Connecting to Discord...")
        await discord_client.start(config.discord_token)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Discord client error: {e}")
        sys.exit(1)
    finally:
        await discord_client.close()

if __name__ == "__main__":
    asyncio.run(main())
