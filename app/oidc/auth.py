import logging

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.core.config import HYDRA_ISSUE_HOST, HYDRA_PUBLIC_HOST
from app.helper.graphql.client import get_gql_client
from app.oidc.schema import UserSchema

from .resources import (
    LOGIN_HINT_DICT,
    LOGIN_HINT_DONGLE_DICT,
    get_temp_user_by_id_role,
    get_user_by_id,
)

jwks_client = PyJWKClient(f"{HYDRA_PUBLIC_HOST}/.well-known/jwks.json")

security = HTTPBearer()


async def check_user_perm(
    perm_codes: list[str], credentials: HTTPAuthorizationCredentials = Depends(security)
) -> UserSchema:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        user_id = payload["https://hasura.io/jwt/claims"]["x-hasura-user-id"]
        role = payload["https://hasura.io/jwt/claims"]["x-hasura-default-role"]

        if role in LOGIN_HINT_DICT.keys():
            # OTP user
            user = await get_temp_user_by_id_role(payload)
            user.type = "otp"
            user.role = role
            async with get_gql_client() as c:
                results = await c.execute(
                    "app/oidc/gql/get_permissions_by_role_code.gql", {"code": role}
                )
            role_perms = results["role_perm"]
            user_perm_codes = [role_perm["perm_code"] for role_perm in role_perms]
            print(f"{user_perm_codes=}")
        elif role in LOGIN_HINT_DONGLE_DICT.keys():
            # DONGLE user
            user = await get_temp_user_by_id_role(payload)
            user.type = "dongle"
            async with get_gql_client() as c:
                results = await c.execute(
                    "app/oidc/gql/get_permissions_by_role_code.gql", {"code": role}
                )
            role_perms = results["role_perm"]
            user_perm_codes = [role_perm["perm_code"] for role_perm in role_perms]
            print(f"{user_perm_codes=}")
        else:
            # 一般 user
            user = await get_user_by_id(user_id)
            if user.is_admin:
                return user
            async with get_gql_client() as c:
                results = await c.execute(
                    "app/oidc/gql/get_perm_code_by_uid.gql", {"user_id": user_id}
                )
            user_perms = results["user_perm"]
            user_perm_codes = [user_perm["perm_code"] for user_perm in user_perms]

        if not any(code in user_perm_codes for code in perm_codes):
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Permission deny.")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token")

    return user


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    logging.debug(f"Received token: {token}")
    try:
        header = jwt.get_unverified_header(token)
        logging.debug(f"Token header: {header}")
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        logging.debug("Successfully retrieved signing key")

        # options for JWT verification
        options = {
            "verify_signature": True,
            "verify_exp": True,
            "verify_nbf": True,
            "verify_iat": True,
            "verify_iss": True,
            "verify_aud": False,
        }
        data = jwt.decode(
            token,
            signing_key.key,
            algorithms=[header["alg"]],
            options=options,
            issuer=HYDRA_ISSUE_HOST,
        )
        logging.debug(f"Decoded token data: {data}")
        payload = jwt.decode(token, options={"verify_signature": False})
        user_id = data["https://hasura.io/jwt/claims"]["x-hasura-user-id"]
        role = payload["https://hasura.io/jwt/claims"]["x-hasura-default-role"]
        if role in LOGIN_HINT_DICT.keys():
            user = await get_temp_user_by_id_role(payload)
            async with get_gql_client() as c:
                results = await c.execute(
                    "app/oidc/gql/get_permissions_by_role_code.gql", {"code": role}
                )
            role_perms = results["role_perm"]
            user_perm_codes = [role_perm["perm_code"] for role_perm in role_perms]
            print(f"{user_perm_codes=}")
        elif role in LOGIN_HINT_DONGLE_DICT.keys():
            user = await get_temp_user_by_id_role(payload)
            async with get_gql_client() as c:
                results = await c.execute(
                    "app/oidc/gql/get_permissions_by_role_code.gql", {"code": role}
                )
            role_perms = results["role_perm"]
            user_perm_codes = [role_perm["perm_code"] for role_perm in role_perms]
            print(f"{user_perm_codes=}")
        else:
            user = await get_user_by_id(user_id)
            if not user:
                raise HTTPException(status_code=404, detail="User not found.")
            return user
    except jwt.exceptions.DecodeError as e:
        logging.error(f"DecodeError: {str(e)}")
        raise HTTPException(
            status_code=401, detail=f"Invalid token structure: {str(e)}"
        )
    except jwt.ExpiredSignatureError as e:
        logging.error(f"ExpiredSignatureError: {str(e)}")
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidIssuerError as e:
        logging.error(f"InvalidIssuerError: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token issuer.")
    except jwt.PyJWTError as e:
        logging.error(f"PyJWTError: {str(e)}")
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
