from fastapi import APIRouter

from app.oidc.dongle_router import router as dongle_router
from app.oidc.router import router as oidc_router

router = APIRouter()
router.include_router(
    oidc_router,
)
router.include_router(
    dongle_router,
    prefix="/dongle",
)
