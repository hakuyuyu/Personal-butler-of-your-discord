
import os
import json
import logging
from dataclasses import dataclass, field
from typing import Set, Dict, Any
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

@dataclass
class Config:
    """Application configuration."""
    discord_token: str
    
    # Telegram
    telegram_bot_token: str
    telegram_chat_id: str
    
    # Monitor Sources
    channel_ids: Set[int] = field(default_factory=set)
    user_ids: Set[int] = field(default_factory=set)
    
    # Enrichment
    deepseek_api_key: str = ""
    enable_enrichment: bool = False
    
    # Contracts
    feed_contracts: Dict[str, Any] = field(default_factory=dict)


def _parse_ids(id_str: str) -> Set[int]:
    ids = set()
    if id_str.strip():
        for i in id_str.split(","):
            i = i.strip()
            if i:
                try:
                    ids.add(int(i))
                except ValueError:
                    pass
    return ids

def load_config() -> Config:
    load_dotenv()
    
    # Simplify for MVP Option B2
    # We just need one Telegram output for now as per spec "User registers a Telegram bot token"
    # But sticking to existing env vars if compatible
    discord_token = os.getenv("DISCORD_BOT_TOKEN")
    
    # Prefer specific vars, fallback to the ones in previous template
    tg_token = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_REGULAR_BOT_TOKEN")
    tg_chat = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("TELEGRAM_REGULAR_CHAT_ID")
    
    channels = os.getenv("DISCORD_CHANNEL_IDS", "")
    users = os.getenv("DISCORD_USER_IDS", "")  # New: monitor specific users
    
    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "")
    enable_enrichment = os.getenv("ENABLE_ENRICHMENT", "false").lower() == "true"
    
    # Load contracts
    contracts = {}
    contract_path = os.getenv("CONTRACTS_FILE", "contracts.json")
    # Resolve relative to this file's parent + up one level (root of worker)
    # assuming config.py is in src/
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    full_path = os.path.join(root_dir, contract_path)
    
    if os.path.exists(full_path):
        try:
            with open(full_path, 'r') as f:
                contracts = json.load(f)
        except Exception as e:
            logger.error(f"Failed to load contracts: {e}")
    else:
        logger.warning(f"Contracts file not found at {full_path}")

    missing = []
    if not discord_token: missing.append("DISCORD_BOT_TOKEN")
    if not tg_token: missing.append("TELEGRAM_BOT_TOKEN")
    if not tg_chat: missing.append("TELEGRAM_CHAT_ID")
    
    if missing:
        raise ValueError(f"Missing env vars: {missing}")

    return Config(
        discord_token=discord_token,
        telegram_bot_token=tg_token,
        telegram_chat_id=tg_chat,
        channel_ids=_parse_ids(channels),
        user_ids=_parse_ids(users),
        deepseek_api_key=deepseek_key,
        enable_enrichment=enable_enrichment,
        feed_contracts=contracts
    )
