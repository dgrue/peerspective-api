import time
import secrets
import jwt
import datetime
from server import settings
from fastapi import HTTPException

HANDOFF_TTL_SECONDS = 60
JWT_EXPIRE = datetime.timedelta(hours=23).seconds

def mint_handoff_code(email: str) -> str:
    now = int(time.time())
    payload = {
        "sub": email,
        "iat": now,
        "exp": now + HANDOFF_TTL_SECONDS,
        "aud": settings.PSP_WEB_HOST,
        "jti": secrets.token_urlsafe(16),
        "typ": "handoff",
    }
    return jwt.encode(payload, settings.APP_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def create_access_token(sub: str, extra: dict | None = None) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "sub": sub,
        "iat": int(now.timestamp()),
        "exp": int(now.timestamp() + JWT_EXPIRE),
        **(extra or {}),
    }
    return jwt.encode(payload, settings.APP_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def verify_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.APP_JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")