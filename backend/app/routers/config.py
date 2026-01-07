from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.user import User
from ..models.config import UserConfig
from .. import schemas
from ..dependencies import get_current_user

router = APIRouter()

@router.post("/", response_model=schemas.ConfigResponse)
async def update_config(
    config: schemas.ConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create or update user configuration."""
    db_config = db.query(UserConfig).filter(UserConfig.user_id == current_user.id).first()
    
    if not db_config:
        db_config = UserConfig(user_id=current_user.id)
        db.add(db_config)
    
    # Update fields
    # In real app: Encrypt discord token here
    db_config.discord_token_encrypted = config.discord_token
    db_config.telegram_regular_token = config.telegram_regular_token
    db_config.telegram_regular_chat_id = config.telegram_regular_chat_id
    db_config.telegram_premium_token = config.telegram_premium_token
    db_config.telegram_premium_chat_id = config.telegram_premium_chat_id
    db_config.alert_channel_ids = config.alert_channel_ids
    db_config.ticker_channel_ids = config.ticker_channel_ids
    db_config.premium_tickers = config.premium_tickers
    db_config.vip_user_ids = config.vip_user_ids
    db_config.gemini_api_key = config.gemini_api_key
    db_config.enable_enrichment = config.enable_enrichment
    
    db.commit()
    db.refresh(db_config)
    return db_config

@router.get("/", response_model=schemas.ConfigResponse)
async def get_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_config = db.query(UserConfig).filter(UserConfig.user_id == current_user.id).first()
    if not db_config:
        # Return empty default or 404
        raise HTTPException(status_code=404, detail="Configuration not found")
    return db_config
