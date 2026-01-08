from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ============ Auth ============
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: int
    email: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ Telegram ============
class TelegramUpdate(BaseModel):
    bot_token: str
    chat_id: str

class TelegramResponse(BaseModel):
    id: int
    chat_id: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ Discord Sources ============
class DiscordSourceCreate(BaseModel):
    source_type: str  # "channel" or "user"
    source_id: str
    label: Optional[str] = None

class DiscordSourceResponse(BaseModel):
    id: int
    source_type: str
    source_id: str
    label: Optional[str]
    feed_contract: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class FeedContractUpdate(BaseModel):
    contract_json: str  # JSON string


# ============ Workers ============
class WorkerCreate(BaseModel):
    name: Optional[str] = "default"

class WorkerResponse(BaseModel):
    id: int
    name: str
    status: str
    last_seen_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class WorkerKeyResponse(BaseModel):
    id: int
    name: str
    api_key: str  # Only returned on creation (plain text)

class WorkerHeartbeat(BaseModel):
    status: str = "active"
    message_count: Optional[int] = None
    error_count: Optional[int] = None


# ============ Config Export ============
class WorkerConfigExport(BaseModel):
    telegram_bot_token: str
    telegram_chat_id: str
    discord_channel_ids: List[str]
    discord_user_ids: List[str]
    feed_contracts: dict
    enable_enrichment: bool = False
