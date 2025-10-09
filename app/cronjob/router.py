import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer

from app.cronjob.audit_focus_generator_cronjob import (
    cleanup_old_failed_records,
    retry_failed_audit_focus_generation,
)
from app.cronjob.audit_session_document_fallback_cronjob import (
    process_missed_audit_focus_triggers,
)
from app.helper.hasura.resource import auth_hasura_events
from app.utils.cronjob_service import handle_today_pending_mail_schedule_jobs

logger = logging.getLogger(__name__)
security = HTTPBearer()

router = APIRouter()


@router.post(
    "/trigger/send_audit_notifiy_mail",
    name="audit notify email: send notify mail",
)
async def trigger_send_notify_mail(
    _=Depends(auth_hasura_events),
):
    """處理今日之前的 pending的稽催信 jobs"""
    try:
        await handle_today_pending_mail_schedule_jobs()
    except Exception as e:
        logger.error(f"處理今日之前 pending的稽催信 jobs發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"處理今日之前 pending的稽催信 jobs失敗: {e}",
        )


@router.post(
    "/trigger/retry_audit_focus_generation",
    name="audit focus generator: retry failed AI generation",
)
async def trigger_retry_audit_focus_generation(
    _=Depends(auth_hasura_events),
):
    """重試失敗的稽核重點產製 AI 生成"""
    try:
        await retry_failed_audit_focus_generation()
    except Exception as e:
        logger.error(f"重試稽核重點產製發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重試稽核重點產製失敗: {e}",
        )


@router.post(
    "/trigger/cleanup_old_failed_generators",
    name="audit focus generator: cleanup old failed records",
)
async def trigger_cleanup_old_failed_generators(
    _=Depends(auth_hasura_events),
):
    """清理過期的失敗記錄"""
    try:
        await cleanup_old_failed_records()
    except Exception as e:
        logger.error(f"清理過期失敗記錄發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清理過期失敗記錄失敗: {e}",
        )


@router.post(
    "/trigger/process_missed_audit_focus_triggers",
    name="audit session document: process missed audit focus triggers",
)
async def trigger_process_missed_audit_focus_triggers(
    _=Depends(auth_hasura_events),
):
    """處理遺漏的稽核重點產製觸發"""
    try:
        await process_missed_audit_focus_triggers()
    except Exception as e:
        logger.error(f"處理遺漏的稽核重點產製觸發發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"處理遺漏的稽核重點產製觸發失敗: {e}",
        )
