from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from .database import get_db
from .models import User, Worker
from .auth_utils import decode_access_token, verify_api_key


def get_current_user(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """Extract and validate user from JWT token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.replace("Bearer ", "")
    payload = decode_access_token(token)
    
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user


def get_worker_from_key(
    x_worker_key: str = Header(None),
    db: Session = Depends(get_db)
) -> Worker:
    """Extract and validate worker from API key header."""
    if not x_worker_key:
        raise HTTPException(status_code=401, detail="Missing X-Worker-Key header")
    
    # Find worker by checking hash
    import hashlib
    key_hash = hashlib.sha256(x_worker_key.encode()).hexdigest()
    
    worker = db.query(Worker).filter(Worker.api_key_hash == key_hash).first()
    
    if not worker:
        raise HTTPException(status_code=401, detail="Invalid worker key")
    
    return worker
