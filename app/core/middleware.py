import contextvars
from os import environ

import jwt
import sentry_sdk
from jwt import PyJWKClient
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

HYDRA_PUBLIC_HOST: str = environ.get("HYDRA_PUBLIC_HOST", "http://hydra:4444")
HYDRA_ISSUE_HOST: str = environ.get(
    "HYDRA_ISSUE_HOST",
    "https://hydra-client--app--acs-audit-platform-copy--meiliapmic.coder.ap-mic.com",
)
jwks_client = PyJWKClient(f"{HYDRA_PUBLIC_HOST}/.well-known/jwks.json")


class SentryMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except Exception as e:
            with sentry_sdk.push_scope() as scope:
                scope.set_context("request", request)
                user_id = "database_user_id"  # when available
                scope.user = {"ip_address": request.client.host, "id": user_id}
                sentry_sdk.capture_exception(e)
            raise e


# 方案 1：使用 contextvars (推薦)
request_context = contextvars.ContextVar("request_context", default={})


class RequestIDMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):
        # 自動產生 Request ID
        ip = self.get_client_ip(request)
        path = request.url.path
        authorization = request.headers.get("authorization", "-")  # 或從 JWT 取出
        user_id = (
            await get_user_id_with_verification(authorization[7:])
            if authorization != "-"
            else "-"
        )
        request_id = f"{request.method}:{path}" or "-"
        action_type = "Request"
        source = f"{request.scope.get('endpoint', '-')}:{request.method}"

        # 設定 context
        context_data = {
            "request_id": request_id,
            "ip": ip,
            "user_id": user_id,
            "action_type": action_type,
            "source": source,
        }
        request_context.set(context_data)

        # 綁定到 request.state 以供其他地方使用
        request.state.logger = logger.bind(**context_data)
        request.state.context = context_data

        response = await call_next(request)
        return response

    def get_client_ip(self, request: Request) -> str:
        """取得真實的客戶端 IP"""
        # 檢查常見的 headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # X-Forwarded-For 可能包含多個 IP，取第一個
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # 其他常見的 headers
        forwarded = request.headers.get("X-Forwarded")
        if forwarded:
            return forwarded
        return request.client.host if request.client else "unknown"


async def get_user_id_with_verification(token: str) -> str:
    """使用完整的 JWT 驗證來取得 user ID"""
    try:
        header = jwt.get_unverified_header(token)
        signing_key = jwks_client.get_signing_key_from_jwt(token)

        # JWT 驗證選項
        options = {
            "verify_signature": True,
            "verify_exp": True,
            "verify_nbf": True,
            "verify_iat": True,
            "verify_iss": True,
            "verify_aud": False,
        }

        # 驗證並解碼 token
        data = jwt.decode(
            token,
            signing_key.key,
            algorithms=[header["alg"]],
            options=options,
            issuer=HYDRA_ISSUE_HOST,
        )
        # 取得 user ID
        user_id = data["https://hasura.io/jwt/claims"]["x-hasura-user-id"]
        return user_id
    except:
        return "-"
