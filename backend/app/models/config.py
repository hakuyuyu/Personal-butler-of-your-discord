from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class UserConfig(Base):
    __tablename__ = "user_configs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Discord Listener Settings
    discord_token_encrypted = Column(String, nullable=False)
    
    # Telegram Bot Settings
    telegram_regular_token = Column(String)
    telegram_regular_chat_id = Column(String)
    telegram_premium_token = Column(String)
    telegram_premium_chat_id = Column(String)
    
    # Channel Configuration (JSON strings)
    alert_channel_ids = Column(Text, default="[]")
    ticker_channel_ids = Column(Text, default="[]")
    premium_tickers = Column(Text, default="[]")
    vip_user_ids = Column(Text, default="[]")
    
    # Enrichment
    gemini_api_key = Column(String, nullable=True)
    enable_enrichment = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User", backref="config")
