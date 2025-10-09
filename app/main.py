import subprocess

import sentry_sdk
from fastapi import FastAPI, status
from fastapi.staticfiles import StaticFiles
from fastapi_csrf_protect.exceptions import CsrfProtectError
from pydantic import ValidationError
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.captcha.router import router as captcha_router
from app.core.middleware import RequestIDMiddleware, SentryMiddleware
from app.helper.hasura import HasuraException
from app.oidc import router as oidc_router
from app.oidc.rsa.rsa import generate_rsa_keys
from app.router import router as api_router
from app.static import STATIC_DIR
from app.templates import TEMPLATE_DIR

from .core.config import ALLOWED_HOSTS, DEBUG, PROJECT_NAME, STAGE

generate_rsa_keys()


# NOTE: 架構參考：https://github.com/nsidnev/fastapi-realworld-example-app
def get_git_head_hash() -> str:
    command = ["git", "rev-parse", "HEAD"]
    process = subprocess.Popen(command, shell=False, stdout=subprocess.PIPE)
    commit_bash = process.stdout.readlines()[0]
    return commit_bash.decode("utf8").strip()


def get_application() -> FastAPI:
    application = FastAPI(
        title=PROJECT_NAME,
        debug=DEBUG,
        version=get_git_head_hash()[:8] if STAGE == "dev" else "1.0.0",
    )

    if STAGE in ("staging", "prod"):
        application.add_middleware(SentryMiddleware)
    application.add_middleware(RequestIDMiddleware)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_HOSTS or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    application.mount("/template", StaticFiles(directory=TEMPLATE_DIR), name="template")
    application.include_router(oidc_router, prefix="/auth")
    application.include_router(captcha_router, prefix="/captcha")
    application.include_router(api_router, prefix="/api")
    return application


app = get_application()


@app.exception_handler(HasuraException)
async def hasura_exception_handler(request: Request, e: HasuraException):
    with sentry_sdk.push_scope() as scope:
        user_id = "hasura"  # when available

        scope.set_context("request", request)
        scope.user = {
            "ip_address": request.client.host,
            "id": user_id,
        }
        scope.set_extra("request", e.message)
        sentry_sdk.capture_message("Hasura 401", e.message)

    return JSONResponse(
        status_code=e.status_code,
        content={"message": e.message},
    )


@app.exception_handler(CsrfProtectError)
def csrf_protect_exception_handler(_: Request, exc: CsrfProtectError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    if STAGE in ("staging", "prod"):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal Server Error"},
        )


@app.exception_handler(ValidationError)
async def validation_handler(request: Request, exc: ValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid request payload"})
