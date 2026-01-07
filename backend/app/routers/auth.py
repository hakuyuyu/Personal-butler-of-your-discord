import os
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from fastapi.responses import RedirectResponse

from ..database import get_db
from ..models.user import User
from ..auth_utils import create_access_token
from .. import schemas

router = APIRouter()

DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
# Ensure this matches your Discord Developer Portal settings
REDIRECT_URI = "http://localhost:8000/auth/discord/callback" 
DISCORD_API_URL = "https://discord.com/api"

@router.get("/discord/login")
async def discord_login():
    """Redirects user to Discord OAuth authorization page."""
    if not DISCORD_CLIENT_ID:
        raise HTTPException(status_code=500, detail="Discord Client ID not configured")
        
    base_url = "https://discord.com/api/oauth2/authorize"
    scope = "identify email"
    return RedirectResponse(
        url=f"{base_url}?client_id={DISCORD_CLIENT_ID}&redirect_uri={REDIRECT_URI}&response_type=code&scope={scope}"
    )

@router.get("/discord/callback", response_model=schemas.Token)
async def discord_callback(code: str, db: Session = Depends(get_db)):
    """Exchanges code for access token and creates/updates user."""
    
    # 1. Exchange code for token
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            f"{DISCORD_API_URL}/oauth2/token",
            data={
                "client_id": DISCORD_CLIENT_ID,
                "client_secret": DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        
        if token_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to get Discord token")
        
        token_data = token_resp.json()
        access_token = token_data["access_token"]
        
        # 2. Get User Info
        user_resp = await client.get(
            f"{DISCORD_API_URL}/users/@me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        if user_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to fetch user info")
            
        discord_user = user_resp.json()
        
    # 3. Create or Update User in DB
    user = db.query(User).filter(User.discord_id == discord_user["id"]).first()
    
    if not user:
        user = User(
            discord_id=discord_user["id"],
            username=discord_user["username"],
            avatar=discord_user.get("avatar"),
            email=discord_user.get("email"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # Update info if changed
        user.username = discord_user["username"]
        user.avatar = discord_user.get("avatar")
        user.email = discord_user.get("email")
        db.commit()
    
    # 4. Create Session Token
    access_token = create_access_token(data={"sub": str(user.id)})
    
    # For now, we return the token JSON directly. 
    # In a real app, you'd redirect to frontend with the token in query param or cookie.
    # To make it easy for frontend dev, let's redirect to frontend with token
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
    return RedirectResponse(f"{frontend_url}/auth/success?token={access_token}")

@router.get("/me", response_model=schemas.UserResponse)
async def get_current_user(request: Request, db: Session = Depends(get_db)):
    # TODO: Implement middleware to verify token and attach user to request
    # detailed implementation needed for current_user dependency
    pass
