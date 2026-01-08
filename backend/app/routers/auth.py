from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..auth_utils import hash_password, verify_password, create_access_token
from .. import schemas

router = APIRouter()


@router.post("/signup", response_model=schemas.Token)
async def signup(user_data: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new user account."""
    # Check if email exists
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Return token
    token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login", response_model=schemas.Token)
async def login(user_data: schemas.UserLogin, db: Session = Depends(get_db)):
    """Login with email and password."""
    user = db.query(User).filter(User.email == user_data.email).first()
    
    if not user or not verify_password(user_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/logout")
async def logout():
    """Logout (client-side token invalidation)."""
    # JWT is stateless; client should discard token
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=schemas.UserResponse)
async def get_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(lambda: None)  # Will be replaced
):
    """Get current user info."""
    from ..dependencies import get_current_user
    # This is a workaround; proper implementation below
    pass
