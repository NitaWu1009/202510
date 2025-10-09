import logging
from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.authority_service import get_authority_by_id
from app.utils.user_service import get_user_by_id

from .schema import (
    BrowseIctLiveExerciseAppealResponse,
    GetIctLiveExerciseAppealsResponse,
)
from .service.ict_live_exercise_appeal import (
    get_ict_live_exercise_appeal_review_by_ict_live_exercise_appeal_id_service,
    get_ict_live_exercise_appeals_service,
    set_ict_live_exercise_appeal_service,
)

logger = logging.getLogger(__name__)
security = HTTPBearer()

router = APIRouter()


@router.post(
    "/set",
    name="ict live exercise appeal:set and upload attachments",
    status_code=status.HTTP_201_CREATED,
    response_model=None,
)
async def set_ict_live_exercise_appeal(
    application_date: date = Form(None),
    applicant_name: str = Form(None),
    applicant_phone: str = Form(None),
    application_number: str = Form(None),
    attack_reference_code: str = Form(None),
    attack_summary: str = Form(None),
    appeal_reason: str = Form(None),
    proof_description: str = Form(None),
    is_completed: bool = Form(...),
    id: UUID | None = Form(None),
    files: list[UploadFile] = File(default=[]),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> None:
    """upsert 資通系統實兵演練申訴書 and 上傳檔案"""
    user = await check_user_perm(["ict-live-exercise-appeal-all-all"], credentials)

    try:
        if user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="admin 禁止操作"
            )
        _user = await get_user_by_id(user.id)
        authority = await get_authority_by_id(_user.get("authority_id"))
        applicant_agency = authority.get("authority_name")
        authority_id = _user.get("authority_id")

        if id:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.ICT_DRILL_COMPLAINT_EDIT,
                data={"username": user.username},
            )
        else:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.ICT_DRILL_COMPLAINT_ADD,
                data={"username": user.username},
            )

        await set_ict_live_exercise_appeal_service(
            id=id,
            application_date=application_date,
            applicant_agency=applicant_agency,
            applicant_name=applicant_name,
            applicant_phone=applicant_phone,
            application_number=application_number,
            attack_reference_code=attack_reference_code,
            attack_summary=attack_summary,
            appeal_reason=appeal_reason,
            proof_description=proof_description,
            authority_id=authority_id,
            files=files,
            is_completed=is_completed,
            credentials=credentials,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"處理資通系統實兵演練申訴書發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"處理資通系統實兵演練申訴書發生錯誤: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"處理新增資通系統實兵演練申訴書失敗: {error_text}",
        )


@router.get(
    "",
    name="ict live exercise appeal:get ict live exercise appeals",
    response_model=GetIctLiveExerciseAppealsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ict_live_exercise_appeals(
    application_date_from: date | None = None,
    application_date_to: date | None = None,
    applicant_agency: str | None = None,
    higher_agency: str | None = None,
    central_agency: str | None = None,
    authority_type: str | None = None,
    property_name: str | None = None,
    security_level: str | None = None,
    sort_order: str = "desc",
    sort_by: str = "application_date",
    status: int | None = None,
    page: int = 1,
    page_num: int = 10,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetIctLiveExerciseAppealsResponse:
    """
    處理 Hasura action，進入資料填報 > 資通系統實兵演練申訴書列表的時候會打這支 action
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
    user = await check_user_perm(["ict-live-exercise-appeal-all-all"], credentials)
    try:
        if not user.is_admin:
            _user = await get_user_by_id(user.id)
            authority = await get_authority_by_id(_user.get("authority_id"))
            applicant_agency = authority.get("authority_name")

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.ICT_DRILL_COMPLAINT_QUERY,
            data={"username": user.username},
        )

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

        return GetIctLiveExerciseAppealsResponse(
            system_msg_code=200,
            system_msg="查詢資通系統實兵演練申訴書列表成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得資通系統實兵演練申訴書列表資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得資通系統實兵演練申訴書列表資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetIctLiveExerciseAppealsResponse(
            system_msg_code=500,
            system_msg=f"取得資通系統實兵演練申訴書列表資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
            data={"page": 0, "page_total": 0, "ict_live_exercise_appeals": []},
        )


@router.get(
    "/browse",
    name="ict live exercise appeal view:browse a ict live exercise appeal view",
    response_model=BrowseIctLiveExerciseAppealResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ict_live_exercise_appeal_browse(
    ict_live_exercise_appeal_id: UUID,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> BrowseIctLiveExerciseAppealResponse:
    """
    處理 Hasura action，進入資料填報 > 資通系統實兵演練審核 > 審核 or 瀏覽的時候會打這支 action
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
    await check_user_perm(["ict-live-exercise-appeal-all-all"], credentials)
    try:
        result = await get_ict_live_exercise_appeal_review_by_ict_live_exercise_appeal_id_service(
            ict_live_exercise_appeal_id=ict_live_exercise_appeal_id,
        )

        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢資通系統實兵演練申訴書 > 瀏覽成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得資通系統實兵演練申訴書> 瀏覽資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得資通系統實兵演練申訴書> 瀏覽資料時發生錯誤: {str(e)}")
            error_text = str(e)
        return BrowseIctLiveExerciseAppealResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"查詢資通系統實兵演練申訴書 > 瀏覽資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )
