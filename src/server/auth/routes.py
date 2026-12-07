import jwt
from fastapi import APIRouter
from fastapi import HTTPException
from pydantic import BaseModel
from server import settings
from server.auth.tokens import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

class ExchangeIn(BaseModel):
    code: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

@router.post("/exchange", response_model=TokenOut)
def exchange(exchangeIn: ExchangeIn):
    try:
        claims = jwt.decode(
            exchangeIn.code, 
            settings.APP_JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM], 
            audience=settings.PSP_WEB_HOST
        )
        if claims.get("typ") != "handoff":
            raise HTTPException(status_code=400, detail="Bad token type")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=400, detail="Expired code")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=400, detail="Invalid code")

    email = claims["sub"]
    token = create_access_token(sub=email.lower())
    return TokenOut(access_token=token)

@router.post("/demo", response_model=TokenOut)
def demo():
    token = create_access_token(sub=settings.DEMO_USER_SUB, extra={"scope": "demo"})
    return TokenOut(access_token=token)
