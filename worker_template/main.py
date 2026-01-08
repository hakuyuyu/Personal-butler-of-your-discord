#!/usr/bin/env python3
import asyncio
import logging
import sys
import os

# Ensure src is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import load_config
from src.telegram_client import TelegramClient
from src.discord_client import create_discord_client
from src.idempotency import IdempotencyCache

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting Worker (Option B2 Model)...")
    
    try:
        config = load_config()
    except Exception as e:
        logger.fatal(f"Config Error: {e}")
        sys.exit(1)

    # Initialize Telegram
    telegram = TelegramClient(
        bot_token=config.telegram_bot_token,
        chat_id=config.telegram_chat_id
    )

    if not await telegram.test_connection():
        sys.exit(1)

    # Initialize Discord Client (The Worker)
    idempotency = IdempotencyCache()
    client = create_discord_client(config, telegram, idempotency)

    try:
        logger.info("Connecting to Discord Gateway...")
        await client.start(config.discord_token)
    except KeyboardInterrupt:
        logger.info("Stopping...")
    except Exception as e:
        logger.error(f"Worker crashed: {e}")
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(main())
