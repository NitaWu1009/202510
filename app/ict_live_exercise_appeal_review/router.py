import logging
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import MEDIA_DIR
from app.helper.auth import verify_hasura_token
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.utlis import get_dt_now_with_tz
from app.ict_live_exercise_appeal.schema import (
    BrowseIctLiveExerciseAppealResponse,
    GetIctLiveExerciseAppealsResponse,
)
from app.ict_live_exercise_appeal.service.ict_live_exercise_appeal import (
    get_ict_live_exercise_appeal_attachment_by_id_service,
    get_ict_live_exercise_appeal_review_by_ict_live_exercise_appeal_id_service,
    get_ict_live_exercise_appeals_service,
    set_ict_live_exercise_appeal_review_service,
)
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .schema import HasuraReviewIctLiveExerciseAppealDataReq

logger = logging.getLogger(__name__)
security = HTTPBearer()

router = APIRouter()


@router.post(
    "/review",
    name="ict live exercise appeal: review ict live exercise appeal review",
    response_model=BrowseIctLiveExerciseAppealResponse,
    status_code=status.HTTP_201_CREATED,
)
async def set_ict_live_exercise_appeal_review_review(
    req: HasuraReviewIctLiveExerciseAppealDataReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> BrowseIctLiveExerciseAppealResponse:
    """審核資通系統實兵演練申訴書"""
    user = await check_user_perm(["ict-live-exercise-review-all-all"], credentials)
    try:
        ict_live_exercise_appeal_review_id = (
            str(req.input.ict_live_exercise_appeal_review_id)
            if req.input.ict_live_exercise_appeal_review_id
            else None
        )

        result = await set_ict_live_exercise_appeal_review_service(
            ict_live_exercise_appeal_review_id=ict_live_exercise_appeal_review_id,
            ict_live_exercise_appeal_id=str(req.input.ict_live_exercise_appeal_id),
            applicant_result=req.input.applicant_result,
            applicant_result_other=str(req.input.applicant_result_other),
            audit_date=req.input.audit_date,
            applicant_result_comment=str(req.input.applicant_result_comment),
        )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.ICT_DRILL_AUDIT_EDIT,
            data={"username": user.username},
        )

        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="審核資通系統實兵演練成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"審核資通系統實兵演練發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"審核資通系統實兵演練發生錯誤: {str(e)}")
            error_text = str(e)
        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理審核資通系統實兵演練失敗: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "",
    name="ict live exercise appeal view:get list",
    response_model=GetIctLiveExerciseAppealsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ict_live_exercise_appeal_reviews(
    application_date_from: date | None = None,
    application_date_to: date | None = None,
    status: int | None = None,
    applicant_agency: str | None = None,
    higher_agency: str | None = None,
    central_agency: str | None = None,
    authority_type: str | None = None,
    property_name: str | None = None,
    security_level: str | None = None,
    sort_order: str = "desc",
    sort_by: str = "application_date",
    page: int = 1,
    page_num: int = 10,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetIctLiveExerciseAppealsResponse:
    """
    處理 Hasura action，進入資料填報 > 資通系統實兵演練審核列表的時候會打這支 action
    Args:
        application_date_from
        application_date_to
        application_agency
        higher_agency
        central_agency
        authority_type
        property_name
        security_level
        sort_order
        sort_by
        status
        page
        page_num
    Returns:
        GetIctLiveExerciseAppealsResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 ict_live_exercise_appeals, page_total, page
    Raises:
        HTTPException: 如果 query過程中有發生錯誤，將返回 500 狀態碼。
    """
    await check_user_perm(["ict-live-exercise-review-all-all"], credentials)

    try:
        result = await get_ict_live_exercise_appeals_service(
            application_date_from=application_date_from,
            application_date_to=application_date_to,
            applicant_agency=applicant_agency,
            higher_agency=higher_agency,
            central_agency=central_agency,
            authority_type=authority_type,
            property_name=property_name,
            security_level=security_level,
            sort_order=sort_order,
            sort_by=sort_by,
            status=status,
            page=page,
            page_num=page_num,
        )

        # filter 掉 status == 0 的 case
        result["ict_live_exercise_appeals"] = [
            appeal
            for appeal in result["ict_live_exercise_appeals"]
            if appeal.get("status") != 0
        ]

        return GetIctLiveExerciseAppealsResponse(
            system_msg_code=200,
            system_msg="查詢資通系統實兵演練申訴書審核列表成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(
                f"取得資通系統實兵演練申訴書審核列表資料時發生錯誤: {e.detail}"
            )
            error_text = e.detail
        else:
            logger.error(f"取得資通系統實兵演練申訴書審核列表資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetIctLiveExerciseAppealsResponse(
            system_msg_code=500,
            system_msg=f"取得資通系統實兵演練申訴書審核列表資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
            data={"page": 0, "page_total": 0, "ict_live_exercise_appeals": []},
        )


@router.get(
    "/browse",
    name="ict live exercise appeal review view:browse a ict live exercise appeal review view",
    response_model=BrowseIctLiveExerciseAppealResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ict_live_exercise_appeal_review_browse(
    ict_live_exercise_appeal_id: UUID,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> BrowseIctLiveExerciseAppealResponse:
    """
    處理 Hasura action，進入資料填報 > 資通系統實兵演練審核 > 瀏覽的時候會打這支 action
    Args:
        ict_live_exercise_appeal_id
    Returns:
        GetIctLiveExerciseAppealsResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 ict_live_exercise_appeal, ict_live_exercise_appeal_attachments, ict_live_exercise_appeal_review
    Raises:
        HTTPException: 如果 query過程中有發生錯誤，將返回 500 狀態碼。
    """
    await check_user_perm(["ict-live-exercise-review-all-all"], credentials)
    try:
        result = await get_ict_live_exercise_appeal_review_by_ict_live_exercise_appeal_id_service(
            ict_live_exercise_appeal_id=ict_live_exercise_appeal_id,
        )

        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢資通系統實兵演練審核 > 瀏覽成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得資通系統實兵演練審核> 瀏覽資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得資通系統實兵演練審核> 瀏覽資料時發生錯誤: {str(e)}")
            error_text = str(e)
        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"取得資通系統實兵演練審核 > 瀏覽資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/review",
    name="ict live exercise appeal review view:review a ict live exercise appeal view",
    response_model=BrowseIctLiveExerciseAppealResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ict_live_exercise_appeal_review_review(
    ict_live_exercise_appeal_id: UUID,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> BrowseIctLiveExerciseAppealResponse:
    """
    處理 Hasura action，進入資料填報 > 資通系統實兵演練審核 > 審核的時候會打這支 action
    Args:
        ict_live_exercise_appeal_id
    Returns:
        GetIctLiveExerciseAppealsResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 ict_live_exercise_appeal, ict_live_exercise_appeal_attachments, ict_live_exercise_appeal_review
    Raises:
        HTTPException: 如果 query過程中有發生錯誤，將返回 500 狀態碼。
    """
    await check_user_perm(["ict-live-exercise-review-all-all"], credentials)
    try:
        result = await get_ict_live_exercise_appeal_review_by_ict_live_exercise_appeal_id_service(
            ict_live_exercise_appeal_id=ict_live_exercise_appeal_id,
        )

        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢資通系統實兵演練審核 > 審核成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得資通系統實兵演練審核> 審核資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得資通系統實兵演練審核> 審核資料時發生錯誤: {str(e)}")
            error_text = str(e)
        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"取得資通系統實兵演練審核 > 審核資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/attachment/{id}/download",
    name="ict live exercise appeal: download attachment file",
)
async def download_file(
    id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    await check_user_perm(["ict-live-exercise-review-all-all"], credentials)
    """下載附件"""
    # get attachment info
    attachment = await get_ict_live_exercise_appeal_attachment_by_id_service(id)
    fpath = MEDIA_DIR / attachment["fpath"]
    if not fpath.exists():
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=f"資通系統實兵演練申訴書附件不存在: {id}",
        )

    file = open(fpath, mode="rb")

    # add watermark
    if Path(fpath).suffix == FileType.pdf:
        now = get_dt_now_with_tz()
        file = add_watermark_to_pdf(
            BytesIO(file.read()), f"{now.strftime('%Y-%m-%d %H:%M')}"
        )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(attachment["fname"])
        )
    }
    # TODO logs
    return StreamingResponse(file, headers=headers)
