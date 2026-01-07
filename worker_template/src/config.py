"""
Configuration loader for the Discord-Telegram relay application.
Loads environment variables and validates required credentials.
Supports multiple channels with different routing configurations.
"""

import os
from dataclasses import dataclass, field
from typing import Set
from dotenv import load_dotenv


@dataclass
class Config:
    """Application configuration."""
    discord_token: str
    
    # Channel 1: Premium/Regular routing (original alert channel)
    telegram_regular_bot_token: str
    telegram_regular_chat_id: str
    telegram_premium_bot_token: str
    telegram_premium_chat_id: str
    alert_channel_ids: Set[int] = field(default_factory=set)
    
    # Channel 2: Ticker-only filtering (new channel)
    telegram_ticker_bot_token: str = ""
    telegram_ticker_chat_id: str = ""
    ticker_channel_ids: Set[int] = field(default_factory=set)
    
    # VIP Users: Messages from these users go to premium bot (across all channels)
    vip_user_ids: Set[int] = field(default_factory=set)
    
    # Enrichment
    deepseek_api_key: str = ""
    enable_enrichment: bool = False


def _parse_channel_ids(channel_str: str) -> Set[int]:
    """Parse comma-separated channel IDs into a set of integers."""
    channel_ids = set()
    if channel_str.strip():
        for ch in channel_str.split(","):
            ch = ch.strip()
            if ch:
                try:
                    channel_ids.add(int(ch))
                except ValueError:
                    print(f"Warning: Invalid channel ID '{ch}', skipping")
    return channel_ids


def load_config() -> Config:
    """
    Load configuration from environment variables.
    
    Returns:
        Config object with validated credentials.
        
    Raises:
        ValueError: If required environment variables are missing.
    """
    load_dotenv()
    
    discord_token = os.getenv("DISCORD_BOT_TOKEN")
    
    # Channel 1: Alert channel (premium/regular routing)
    telegram_regular_token = os.getenv("TELEGRAM_REGULAR_BOT_TOKEN")
    telegram_regular_chat_id = os.getenv("TELEGRAM_REGULAR_CHAT_ID")
    telegram_premium_token = os.getenv("TELEGRAM_PREMIUM_BOT_TOKEN")
    telegram_premium_chat_id = os.getenv("TELEGRAM_PREMIUM_CHAT_ID")
    alert_channels = os.getenv("DISCORD_CHANNEL_IDS", "")
    
    # Channel 2: Ticker-only channel
    telegram_ticker_token = os.getenv("TELEGRAM_TICKER_BOT_TOKEN", "")
    telegram_ticker_chat_id = os.getenv("TELEGRAM_TICKER_CHAT_ID", "")
    ticker_channels = os.getenv("DISCORD_TICKER_CHANNEL_IDS", "")
    
    # VIP Users: Messages from these users always go to premium bot
    vip_users = os.getenv("DISCORD_VIP_USER_IDS", "")
    
    # Enrichment
    deepseek_api_key = os.getenv("DEEPSEEK_API_KEY", "")
    enable_enrichment = os.getenv("ENABLE_ENRICHMENT", "false").lower() == "true"
    
    # Validate required fields
    missing = []
    if not discord_token:
        missing.append("DISCORD_BOT_TOKEN")
    if not telegram_regular_token:
        missing.append("TELEGRAM_REGULAR_BOT_TOKEN")
    if not telegram_regular_chat_id:
        missing.append("TELEGRAM_REGULAR_CHAT_ID")
    if not telegram_premium_token:
        missing.append("TELEGRAM_PREMIUM_BOT_TOKEN")
    if not telegram_premium_chat_id:
        missing.append("TELEGRAM_PREMIUM_CHAT_ID")
    
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
    
    return Config(
        discord_token=discord_token,
        telegram_regular_bot_token=telegram_regular_token,
        telegram_regular_chat_id=telegram_regular_chat_id,
        telegram_premium_bot_token=telegram_premium_token,
        telegram_premium_chat_id=telegram_premium_chat_id,
        alert_channel_ids=_parse_channel_ids(alert_channels),
        telegram_ticker_bot_token=telegram_ticker_token,
        telegram_ticker_chat_id=telegram_ticker_chat_id,
        ticker_channel_ids=_parse_channel_ids(ticker_channels),
        vip_user_ids=_parse_channel_ids(vip_users),
        deepseek_api_key=deepseek_api_key,
        enable_enrichment=enable_enrichment,
    )

