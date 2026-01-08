import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from cryptography.fernet import Fernet
import os

from ..database import get_db
from ..models import User, TelegramTarget, DiscordSource
from .. import schemas
from ..dependencies import get_current_user

router = APIRouter()

# Encryption key for Telegram tokens (should be in env)
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
fernet = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)


def encrypt_token(token: str) -> str:
    return fernet.encrypt(token.encode()).decode()


def decrypt_token(encrypted: str) -> str:
    return fernet.decrypt(encrypted.encode()).decode()


# ============ Telegram ============

@router.put("/telegram", response_model=schemas.TelegramResponse)
async def update_telegram(
    data: schemas.TelegramUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Set or update Telegram bot configuration."""
    target = db.query(TelegramTarget).filter(TelegramTarget.user_id == current_user.id).first()
    
    if not target:
        target = TelegramTarget(user_id=current_user.id)
        db.add(target)
    
    target.bot_token_encrypted = encrypt_token(data.bot_token)
    target.chat_id = data.chat_id
    
    db.commit()
    db.refresh(target)
    return target


@router.get("/telegram", response_model=schemas.TelegramResponse)
async def get_telegram(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get Telegram configuration (token masked)."""
    target = db.query(TelegramTarget).filter(TelegramTarget.user_id == current_user.id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Telegram not configured")
    return target


# ============ Discord Sources ============

@router.post("/discord_sources", response_model=schemas.DiscordSourceResponse)
async def create_discord_source(
    data: schemas.DiscordSourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a Discord channel or user to monitor."""
    if data.source_type not in ("channel", "user"):
        raise HTTPException(status_code=400, detail="source_type must be 'channel' or 'user'")
    
    source = DiscordSource(
        user_id=current_user.id,
        source_type=data.source_type,
        source_id=data.source_id,
        label=data.label,
        feed_contract="{}"
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.get("/discord_sources", response_model=List[schemas.DiscordSourceResponse])
async def list_discord_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all Discord sources for current user."""
    sources = db.query(DiscordSource).filter(DiscordSource.user_id == current_user.id).all()
    return sources


@router.delete("/discord_sources/{source_id}")
async def delete_discord_source(
    source_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove a Discord source."""
    source = db.query(DiscordSource).filter(
        DiscordSource.id == source_id,
        DiscordSource.user_id == current_user.id
    ).first()
    
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    db.delete(source)
    db.commit()
    return {"message": "Source deleted"}


@router.put("/discord_sources/{source_id}/feed_contract")
async def update_feed_contract(
    source_id: int,
    data: schemas.FeedContractUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update feed contract for a Discord source."""
    source = db.query(DiscordSource).filter(
        DiscordSource.id == source_id,
        DiscordSource.user_id == current_user.id
    ).first()
    
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    # Validate JSON
    try:
        json.loads(data.contract_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    source.feed_contract = data.contract_json
    db.commit()
    return {"message": "Feed contract updated"}


# ============ Worker Config Export ============

@router.get("/worker", response_model=schemas.WorkerConfigExport)
async def get_worker_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export merged worker configuration for download."""
    # Get Telegram
    telegram = db.query(TelegramTarget).filter(TelegramTarget.user_id == current_user.id).first()
    if not telegram:
        raise HTTPException(status_code=400, detail="Telegram not configured")
    
    # Get Discord sources
    sources = db.query(DiscordSource).filter(DiscordSource.user_id == current_user.id).all()
    
    channel_ids = [s.source_id for s in sources if s.source_type == "channel"]
    user_ids = [s.source_id for s in sources if s.source_type == "user"]
    
    # Build contracts dict
    contracts = {"default": {}}
    for s in sources:
        if s.feed_contract and s.feed_contract != "{}":
            try:
                contracts[s.source_id] = json.loads(s.feed_contract)
            except:
                pass
    
    return {
        "telegram_bot_token": decrypt_token(telegram.bot_token_encrypted),
        "telegram_chat_id": telegram.chat_id,
        "discord_channel_ids": channel_ids,
        "discord_user_ids": user_ids,
        "feed_contracts": contracts,
        "enable_enrichment": False  # TODO: Add to user settings
    }
