"""Config"""

import logging
import sys
from distutils.util import strtobool
from os import environ
from pathlib import Path
from typing import List

import sentry_sdk
from fastapi.templating import Jinja2Templates
from fastapi_csrf_protect import CsrfProtect
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.templates import TEMPLATE_DIR

from .logging import InterceptHandler, logger
from .middleware import request_context

# basic config, version, cors, debug, key
# NOTE: remember to set the project name, it's useful to debug
# NOTE: remember to set version, it's useful to debug
# NOTE: remember to change secret_key, improve the security
# import os, binascii; binascii.hexlify(os.urandom(12));

SECRET_KEY: str = environ.get("SECRET_KEY", "HASURA_ACTION_TOKEN")

ALLOWED_HOSTS: List[str] = ["*"]
DEBUG: bool = bool(strtobool(environ.get("DEBUG", "f")))

PROJECT_NAME: str = "sample-api"
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
FQDN: str = "sample.ap-mic.com"
TIME_ZONE: str = environ.get("TIME_ZONE", "Asia/Taipei")
STAGE: str = environ.get("STAGE", "dev")

# oidc config
# NOTE: This use for OIDC, and protect OIDC Login, Register
HYDRA_ADMIN_HOST: str = environ.get("URLS_HYDRA_ADMIN", "http://hydra:4445")
HYDRA_PUBLIC_HOST: str = environ.get("HYDRA_PUBLIC_HOST", "http://hydra:4444")
HYDRA_ISSUE_HOST: str = environ.get(
    "HYDRA_ISSUE_HOST",
    "https://hydra-client--app--acs-audit-platform-copy--meiliapmic.coder.ap-mic.com",
)
PAGE_HOST: str = environ.get(
    "PAGE_HOST", "https://vue--app--acs-page--mukifrank0000.coder.ap-mic.com"
)
SECRETS_HASURA: str = environ.get("SECRETS_HASURA", "hasuraadminsecret")
HASURA_ENDPOINT: str = environ.get("URLS_HASURA", "http://hasura:8080/v1/graphql")

ACS_MODEL_HOST: str = environ.get(
    "ACS_MODEL_HOST",
    "https://fastapi--dev--mock-api--meiliapmic.coder.ap-mic.com/api/acs_model",
)
ACS_CHAT_API_ENDPOINT: str = ACS_MODEL_HOST + "/chat/completions"

ACS_CHAT_API_TOKEN: str = environ.get(
    "ACS_CHAT_API_TOKEN", "sk-a7c15f75cde4419e82a3fdf9941ff757"
)

# API headers
ACS_CHAT_API_HEADERS: dict = {
    "Authorization": f"Bearer {ACS_CHAT_API_TOKEN}",
    "Content-Type": "application/json",
}
TEMPLATES = Jinja2Templates(directory=TEMPLATE_DIR)

# Dir path for file
MEDIA_DIR: Path = PROJECT_ROOT / "media"
DATA_SEARCH_DIR: Path = MEDIA_DIR / "data_search"
AUDIT_DIR: Path = MEDIA_DIR / "audit"
AUDIT_STATISTIC_GENERATOR_DIR: Path = MEDIA_DIR / "audit_statistic_generator"
DASHBOARD_DIR: Path = MEDIA_DIR / "dashboard"
NEXT_OBSERVER_DIR: Path = MEDIA_DIR / "next_observer"
AUDIT_DOC_DIR: Path = MEDIA_DIR / "audit_document"
NEXT_COMMITTEE_DIR: Path = MEDIA_DIR / "next_committee"
AUDIT_SESSIONS_DIR: Path = MEDIA_DIR / "audit_sessions"
AUDIT_SESSION_NOTIFICATIONS_DIR: Path = MEDIA_DIR / "audit_session_notifications"
SECOND_PARTY_AUDIT_REPORTS_DIR: Path = MEDIA_DIR / "second_party_audit_reports"
SOCIAL_ENGINEERING_EXERCISES_DIR: Path = MEDIA_DIR / "social_engineering_exercises"
ICT_LIVE_EXERCISE_APPEAL_DIR: Path = MEDIA_DIR / "ict_live_exercise_appeals"
PRE_AUDIT_NOTIFICATION_DIR: Path = MEDIA_DIR / "pre_audit_notifications"
SAMPLE_FILES_DIR: Path = PROJECT_ROOT / "media_sample_files"


@CsrfProtect.load_config
def get_csrf_config():
    class getSettings(BaseModel):
        secret_key: str = SECRET_KEY

    return getSettings()


# logging config
LOGGING_LEVEL = logging.DEBUG if DEBUG else logging.INFO
logging.basicConfig(
    handlers=[InterceptHandler(level=LOGGING_LEVEL)], level=LOGGING_LEVEL
)
LOGURU_FORMAT = (
    "<green>{time:YYYY-MM-DD-HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "Action: <cyan>{extra[action_type]}</cyan> | "
    "IP: {extra[ip]} | "
    "RequestID: {extra[request_id]} | "
    "UserID: {extra[user_id]} | "
    "Msg: <level>{message}</level> | "
    "Source: {name}:{function}:{line}"
)


# 自動添加 context 的 filter
def add_request_context(record):
    """自動為所有 log 添加 request context"""
    context = request_context.get({})
    extra = record.get("extra", {})

    # 合併 context 和原有的 extra
    merged_extra = {
        "action_type": context.get("action_type", "-"),
        "ip": context.get("ip", "-"),
        "request_id": context.get("request_id", "-"),
        "user_id": context.get("user_id", "-"),
        **extra,  # extra 中的值會覆蓋 context 中的同名值
    }

    record["extra"] = merged_extra
    return True


logger.configure(
    handlers=[
        {
            "sink": sys.stderr,
            "level": LOGGING_LEVEL,
            "format": LOGURU_FORMAT,
            "enqueue": True,
            "catch": True,
            "filter": add_request_context,  # 加入 filter 來預處理記錄
        }
    ],
)

# sentry config
# NOTE: if enable sentry, you need to set dsn
ENABLE_SENTRY: bool = False
SENTRY_DSN = "https://8afd8db1bb8a4e3b9ce474d1eed2da1e@sentry-az.ap-mic.com/7"
if ENABLE_SENTRY and STAGE in ("staging", "prod") and SENTRY_DSN:
    sentry_sdk.init(
        SENTRY_DSN,
        traces_sample_rate=0.2,
        environment=STAGE,
    )

# Hydra ApiException Redirect URL
HYDRA_FAILED_REDIRECT_URL = environ.get("HYDRA_FAILED_REDIRECT_URL", "https://")


class MailSettings(BaseSettings):
    """Mail settings for sending emails."""

    EMAIL_HOST: str = environ.get("EMAIL_HOST", "")
    EMAIL_PORT: int = environ.get("EMAIL_PORT", 587)
    EMAIL_USER: str = environ.get("EMAIL_USER", "")
    EMAIL_PASSWORD: str = environ.get("EMAIL_PASSWORD", "")
    EMAIL_USE_TLS: bool = environ.get("EMAIL_USE_TLS", True)
    EMAIL_TEMPLATES_DIR: Path = TEMPLATE_DIR / "email"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
