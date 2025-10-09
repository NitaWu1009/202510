import logging

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.oidc.resources import LOGIN_HINT_DICT

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def get_user_role_by_credential(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    """利用credentials查詢user使用otp登入回傳相關角色
    Args:
        credentials (HTTPAuthorizationCredentials)
    Returns:
        user_role(str): 使用者角色
    """
    token = credentials.credentials
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        role = payload["https://hasura.io/jwt/claims"]["x-hasura-default-role"]

        if role in LOGIN_HINT_DICT.keys():
            role = LOGIN_HINT_DICT[role]["source"]

    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token")

    return role
