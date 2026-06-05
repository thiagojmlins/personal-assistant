from fastapi import Header, HTTPException
from app.config import settings


async def require_api_key(authorization: str = Header(...)) -> None:
    if authorization != f"Bearer {settings.API_KEY}":
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
