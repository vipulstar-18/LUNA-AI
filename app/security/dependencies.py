from fastapi import Header, HTTPException, status

from app.config import get_settings


def require_local_api_key(x_luna_api_key: str | None = Header(default=None)) -> None:
    expected = get_settings().local_api_key
    if expected and x_luna_api_key != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid LUNA API key")
