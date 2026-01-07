from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# User Schemas
class UserBase(BaseModel):
    discord_id: str
    username: str
    avatar: Optional[str] = None
    email: Optional[str] = None

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# Token Schema
class Token(BaseModel):
    access_token: str
    token_type: str

# Config Schemas
class ConfigUpdate(BaseModel):
    discord_token: str
    telegram_regular_token: str
    telegram_regular_chat_id: str
    telegram_premium_token: str
    telegram_premium_chat_id: str
    # Optional fields
    alert_channel_ids: Optional[str] = "[]"
    ticker_channel_ids: Optional[str] = "[]"
    premium_tickers: Optional[str] = "[]"
    vip_user_ids: Optional[str] = "[]"
    gemini_api_key: Optional[str] = None
    enable_enrichment: bool = False

class ConfigResponse(ConfigUpdate):
    id: int
    user_id: int
    discord_token_encrypted: str # We might not want to return this, but for now
    
    class Config:
        from_attributes = True
