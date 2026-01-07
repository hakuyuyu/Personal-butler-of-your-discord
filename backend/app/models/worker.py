from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class WorkerStatus(Base):
    __tablename__ = "worker_status"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    status = Column(String, default="stopped")  # stopped, running, error
    pid = Column(Integer, nullable=True)
    last_heartbeat = Column(DateTime(timezone=True), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    
    user = relationship("User", backref="worker_status")
