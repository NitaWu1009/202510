from fastapi import Header, HTTPException, status

from app.core.config import SECRET_KEY


def verify_hasura_token(token: str = Header(...)):
    if token != SECRET_KEY:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token invalid")
