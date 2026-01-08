from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base


class TelegramTarget(Base):
    """User's Telegram bot configuration (encrypted at rest)."""
    __tablename__ = "telegram_targets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    bot_token_encrypted = Column(String, nullable=False)  # Encrypted
    chat_id = Column(String, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    user = relationship("User", backref="telegram_target")


class DiscordSource(Base):
    """A Discord channel or user to monitor."""
    __tablename__ = "discord_sources"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    source_type = Column(String, nullable=False)  # "channel" or "user"
    source_id = Column(String, nullable=False)    # Discord ID
    label = Column(String, nullable=True)         # Friendly name
    
    # Feed contract (JSON blob)
    feed_contract = Column(Text, default="{}")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", backref="discord_sources")


class Worker(Base):
    """Worker instance registered by user."""
    __tablename__ = "workers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    name = Column(String, default="default")
    api_key_hash = Column(String, nullable=False)  # Hashed, never stored plain
    
    status = Column(String, default="inactive")    # inactive, active, error
    last_seen_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", backref="workers")
