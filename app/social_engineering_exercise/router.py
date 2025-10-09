import logging
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import SOCIAL_ENGINEERING_EXERCISES_DIR
from app.helper.auth import verify_hasura_token
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.utlis import get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.cronjob_service import (
    create_social_engineering_drill_reminder_mail_schedule_job,
)
from app.utils.file_service import export_social_engineering_exercise_management_file
from app.utils.user_service import get_user_by_id

from .schema import (
    CreateSocialEngineeringExercisesManagementResponse,
    DeleteSocialEngineeringExercisesResponse,
    GetSocialEngineeringExerciseManagementsResponse,
    GetSocialEngineeringExercisesResponse,
    HasuraCreateSocialEngineeringExerciseManagementsReq,
    HasuraDeleteSocialEngineeringExercisesReq,
    HasuraGetSocialEngineeringExercisePageReq,
    HasuraGetSocialEngineeringExercisesReq,
    SocialEngineeringExerciseManagementExportRequest,
    SocialEngineeringExerciseManagementImport,
    SocialEngineeringExerciseManagementImportResponse,
)
from .services.social_engineering_exercise import (
    create_social_engineering_exercise_service,
    create_social_engineering_exercises_management_service,
    delete_social_engineering_exercise_service,
    get_prepare_social_engineering_exercise_service,
    get_social_engineering_exercise_attachment_items_service,
    get_social_engineering_exercise_managements_list_service,
    get_social_engineering_exercise_managements_service,
    get_social_engineering_exercise_service,
    get_social_engineering_exercises_detail_service,
    validate_and_import_social_engineering_exercise_managements_xlsx,
)

router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


@router.get(
    "",
    name="social engineering exercises:get list",
    response_model=GetSocialEngineeringExerciseManagementsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_social_engineering_exercise(
    req: HasuraGetSocialEngineeringExercisePageReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetSocialEngineeringExerciseManagementsResponse:
    """
    Action事件，當用戶進到 社交工程演練管理 場次列表，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可以瀏覽/新增 社交工程演練管理 的場次。
    2. 根據 `authority_name, central_name, higher_name`，查詢 get_social_engineering_exercise_managements_list_service
    3. 回傳包含符合規則的 社交工程演練管理 場次。
    Args:
        req (HasuraGetSocialEngineeringExercisePageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetIctLiveExerciseAppealsResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 get_social_engineering_exercises, page_total, page
    Raises:
        HTTPException: 如果處理過程中發生獲取 社交工程演練管理 列表，將返回 500 狀態碼。

    """
    user = await check_user_perm(["social-engineering-exercise-all-all"], credentials)
    limit = req.input.limit
    offset = req.input.offset
    authority_name = req.input.authority_name
    higher_name = req.input.higher_name
    central_name = req.input.central_name
    authority_type = req.input.authority_type
    property_name = req.input.property_name
    security_level = req.input.security_level
    is_fully_completed = req.input.is_fully_completed
    sort_order = req.input.sort_order
    sort_by = req.input.sort_by
    try:
        authority_id = None
        if not user.is_admin:
            _user = await get_user_by_id(user.id)
            authority_id = _user.get("authority_id")
        result = await get_social_engineering_exercise_managements_list_service(
            limit=limit,
            offset=offset,
            sort_order=sort_order,
            sort_by=sort_by,
            authority_name=authority_name,
            higher_name=higher_name,
            central_name=central_name,
            roc_year=None,
            authority_type=authority_type,
            property_name=property_name,
            security_level=security_level,
            is_fully_completed=is_fully_completed,
            keyword=None,
            authority_id=authority_id,
        )

        return GetSocialEngineeringExerciseManagementsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢社交工程演練列表成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得社交工程演練列表資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得社交工程演練列表資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetSocialEngineeringExerciseManagementsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"取得社交工程演練列表資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/managements",
    name="social engineering exercise managements:get list",
    response_model=GetSocialEngineeringExerciseManagementsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_social_engineering_exercise_managements(
    req: HasuraGetSocialEngineeringExercisePageReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetSocialEngineeringExerciseManagementsResponse:
    """
    Action事件，當用戶進到 社交工程演練管理 場次列表，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可以瀏覽/新增 社交工程演練管理 的場次。
    2. 根據 `authority_name, central_name, higher_name`，查詢 get_social_engineering_exercise_managements_list_service
    3. 回傳包含符合規則的 社交工程演練管理 場次。
    Args:
        req (HasuraGetSocialEngineeringExercisePageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetIctLiveExerciseAppealsResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 get_social_engineering_exercises, page_total, page
    Raises:
        HTTPException: 如果處理過程中發生獲取 社交工程演練管理 列表，將返回 500 狀態碼。

    """
    user = await check_user_perm(
        ["social-engineering-exercise-management-all-all"], credentials
    )
    limit = req.input.limit
    offset = req.input.offset
    keyword = req.input.keyword
    roc_year = req.input.roc_year
    authority_name = req.input.authority_name
    higher_name = req.input.higher_name
    central_name = req.input.central_name
    authority_type = req.input.authority_type
    property_name = req.input.property_name
    security_level = req.input.security_level
    is_fully_completed = req.input.is_fully_completed
    sort_order = req.input.sort_order
    sort_by = req.input.sort_by
    try:
        result = await get_social_engineering_exercise_managements_list_service(
            limit=limit,
            offset=offset,
            sort_order=sort_order,
            sort_by=sort_by,
            authority_name=authority_name,
            higher_name=higher_name,
            central_name=central_name,
            roc_year=roc_year,
            authority_type=authority_type,
            property_name=property_name,
            security_level=security_level,
            is_fully_completed=is_fully_completed,
            keyword=keyword,
            authority_id=None,
        )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_QUERY,
            data={"username": user.username},
        )

        return GetSocialEngineeringExerciseManagementsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢社交工程演練管理列表成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得社交工程演練管理列表資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得社交工程演練管理列表資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetSocialEngineeringExerciseManagementsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"取得社交工程演練管理列表資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "",
    name="social engineering exercise:create social engineering exercise management",
    response_model=CreateSocialEngineeringExercisesManagementResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_social_engineering_exercises(
    req: HasuraCreateSocialEngineeringExerciseManagementsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CreateSocialEngineeringExercisesManagementResponse:
    """
    處理 Hasura action，當 社交工程演練管理 > 新增社交工程演練的時候會打這支 action
    1. 撈出所有機關
    2. 新增社交工程演練
    3. 準備回傳給前端的資料結構
    Args:
        HasuraCreateSocialEngineeringExerciseManagementsReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        CreateSocialEngineeringExercisesManagementResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 social_engineering_exercises這個欄位和
    Raises:
        HTTPException:
    """
    user = await check_user_perm(
        ["social-engineering-exercise-management-all-all"], credentials
    )
    try:
        authorities_id = req.input.authorities_id
        fill_start_date = req.input.fill_start_date
        fill_end_date = req.input.fill_end_date
        fill_count = req.input.fill_count
        create_social_engineering_exercises_management = []
        for authority_id in authorities_id:
            # 組裝新增社交工程演練需要的相關欄位
            creating_social_engineering_exercise_resp = (
                await get_prepare_social_engineering_exercise_service(
                    authority_id, fill_start_date, fill_end_date, fill_count
                )
            )
            create_social_engineering_exercises_management.append(
                creating_social_engineering_exercise_resp
            )
        create_social_engineering_exercise_management_resp = (
            await create_social_engineering_exercises_management_service(
                objects=create_social_engineering_exercises_management
            )
        )
        created_items = create_social_engineering_exercise_management_resp["returning"]

        # 建立稽催信 job
        for item in created_items:
            resource_id = item.get("id")
            calculate_date = item.get("fill_end_date")

            await create_social_engineering_drill_reminder_mail_schedule_job(
                resource_id=resource_id, calculate_date=calculate_date, payload={}
            )
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_ADD,
            data={"username": user.username},
        )
        return CreateSocialEngineeringExercisesManagementResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg=f"成功建立 {len(created_items)} 筆社交工程演練資料",
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"新增社交工程演練管理資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"新增社交工程演練管理資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return CreateSocialEngineeringExercisesManagementResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"新增社交工程演練管理資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/detail",
    name="social engineering exercise:get authority social engineering exercises",
    response_model=GetSocialEngineeringExercisesResponse,
    status_code=status.HTTP_200_OK,
)
async def get_social_engineering_exercises_detail(
    req: HasuraGetSocialEngineeringExercisesReq,
    _: dict = Depends(verify_hasura_token),
) -> GetSocialEngineeringExercisesResponse:
    """
    處理 Hasura action，當 社交工程演練管理 > 新增社交工程演練的時候會打這支 action
    1. 撈出該社交工程演練管理的所有填寫次數資料，依照最後更新時間排序。
    2. 準備回傳給前端的資料結構
    Args:
        HasuraGetSocialEngineeringExercisesReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetSocialEngineeringExercisesResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 social_engineering_exercises這個欄位和
    Raises:
        HTTPException:
    """
    try:
        social_engineering_exercise_management_id = (
            req.input.social_engineering_exercise_management_id
        )

        # 獲取社交工程演練需要的所有填寫資料
        get_social_engineering_exercises_detail = (
            await get_social_engineering_exercises_detail_service(
                social_engineering_exercise_management_id
            )
        )

        return GetSocialEngineeringExercisesResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取社交工程演練資料成功",
            timestamp=datetime.now(timezone.utc),
            data=get_social_engineering_exercises_detail,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"獲獲取社交工程演練資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"獲獲取社交工程演練資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetSocialEngineeringExercisesResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"獲獲取社交工程演練資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.delete(
    "",
    name="social engineering exercise:delete authority social engineering exercise",
    response_model=DeleteSocialEngineeringExercisesResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_social_engineering_exercises_detail(
    req: HasuraDeleteSocialEngineeringExercisesReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> DeleteSocialEngineeringExercisesResponse:
    """
    處理 Hasura action，當 社交工程演練管理 > 社交工程演練瀏覽 > 刪除 的時候會打這支 action
    1. 檢查是否有該社交工程演練ID。
    2. 更新社交工程演練相關資料的狀態為已刪除。
    3. 更新社交工程演練管理的填寫次數。
    4. 準備回傳給前端的資料結構
    Args:
        HasuraGetSocialEngineeringExercisesReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        DeleteSocialEngineeringExercisesResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
    Raises:
        HTTPException:
    """
    user = await check_user_perm(
        ["social-engineering-exercise-management-all-all"], credentials
    )
    try:
        social_engineering_exercise_id = req.input.id

        # 獲取該社交工程演練相關資料
        get_social_engineering_exercises_detail = (
            await get_social_engineering_exercise_service(
                social_engineering_exercise_id
            )
        )
        if not get_social_engineering_exercises_detail:
            logger.error(
                f"社交工程演練資料不存在，ID: {social_engineering_exercise_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="社交工程演練資料不存在",
            )
        # 刪除社交工程演練相關資料
        await delete_social_engineering_exercise_service(
            id=social_engineering_exercise_id,  # 這裡傳入ID來刪除
            social_engineering_exercise_management_id=get_social_engineering_exercises_detail[
                0
            ].get(
                "social_engineering_exercise_management_id"
            ),
        )
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_DELETE,
            data={"username": user.username},
        )
        return DeleteSocialEngineeringExercisesResponse(
            system_msg_code=status.HTTP_204_NO_CONTENT,
            system_msg="刪除社交工程演練資料成功",
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"刪除社交工程演練資料成功: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"刪除社交工程演練資料成功: {str(e)}")
            error_text = str(e)

        return DeleteSocialEngineeringExercisesResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"刪除社交工程演練資料成功: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/detail",
    name="social engineering exercise:create/update social engineering exercise and upload attachment",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
)
async def upsert_social_engineering_exercises_detail(
    social_engineering_exercise_management_id: UUID = Form(...),
    is_completed: bool = Form(...),
    social_engineering_exercise_attachment_id: UUID = Form(None),
    exercise_overview: str = Form(None),
    social_engineering_exercise_start_date: date = Form(None),
    social_engineering_exercise_end_date: date = Form(None),
    exercise_criteria: bool = Form(None),
    group_a_count: int = Form(None),
    group_b_count: int = Form(None),
    group_c_count: int = Form(None),
    group_d_count: int = Form(None),
    exercise_review: str = Form(None),
    exercise_additional_suggestion: str = Form(None),
    exercise_attachment_description: str = Form(None),
    editor_type: str = Form(None),
    editor_id: UUID = Form(None),
    id: UUID | None = Form(None),
    file: UploadFile | None = File(None),
    # _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> None:
    """
    處理 Hasura action，當 社交工程演練管理 > 新增社交工程演練的時候會打這支 action
    1. 撈出所有機關
    2. 新增社交工程演練
    3. 準備回傳給前端的資料結構
    Args:
        HasuraUpsertSocialEngineeringExerciseReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        UpsertSocialEngineeringExercisesResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 social_engineering_exercises這個欄位和
    Raises:
        HTTPException:
    """
    # 新增社交或更新工程演練
    try:
        user = await check_user_perm(
            ["social-engineering-exercise-all-all"], credentials
        )
        if id:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.SOCIAL_ENGINEERING_EDIT,
                data={"username": user.username},
            )
        else:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.SOCIAL_ENGINEERING_ADD,
                data={"username": user.username},
            )
        await create_social_engineering_exercise_service(
            id=id,
            social_engineering_exercise_management_id=social_engineering_exercise_management_id,
            exercise_overview=exercise_overview,
            social_engineering_exercise_start_date=social_engineering_exercise_start_date,
            social_engineering_exercise_end_date=social_engineering_exercise_end_date,
            exercise_criteria=exercise_criteria,
            group_a_count=group_a_count,
            group_b_count=group_b_count,
            group_c_count=group_c_count,
            group_d_count=group_d_count,
            exercise_review=exercise_review,
            exercise_additional_suggestion=exercise_additional_suggestion,
            is_completed=is_completed,
            exercise_attachment_description=exercise_attachment_description,
            social_engineering_exercise_attachment_id=social_engineering_exercise_attachment_id,
            editor_id=editor_id,
            editor_type=editor_type,
            file=file,
        )
        return None
    except Exception as e:
        logger.error(f"新增或更新社交工程演練資料時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="新增或更新社交工程演練資料失敗",
        )


@router.get(
    "/file/{id}/download",
    name="social engineering exercise: download attachment file",
)
async def download_file(
    id: UUID,
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載附件"""

    # get attachment info

    attachment = await get_social_engineering_exercise_attachment_items_service(id)

    if not attachment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")
    fpath = SOCIAL_ENGINEERING_EXERCISES_DIR / attachment[0]["fpath"]

    if not fpath.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    file = open(fpath, mode="rb")

    # add watermark
    if Path(fpath).suffix == FileType.pdf:
        now = get_dt_now_with_tz()
        file = add_watermark_to_pdf(
            BytesIO(file.read()), f"{user.username} {now.strftime('%Y-%m-%d %H:%M')}"
        )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(attachment[0]["fname"])
        )
    }
    # TODO logs
    return StreamingResponse(file, headers=headers)


@router.post(
    "/managements/import",
    name="social engineering exercise managements: import from XLSX",
    response_model=SocialEngineeringExerciseManagementImportResponse,
)
async def import_social_engineering_exercise_managements(
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入社交工程管理資料

    將 XLSX 檔案中的社交工程管理資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位，標示「必填」者不可為空值：
    - ID：系統用欄位，若為新增資料請留空（非必填）
    - 稽核日期：必填
    - 機關名稱：非必填
    - 填寫日期：必填
    - 填寫次數：必填
    - 寄信時間：非必填
    - 最後填寫日期：非必填
    - 已填次數：非必填
    - 本年度填報標準：非必填
    - 刪除：必填

    Returns:
        匯入結果，包含成功匯入的社交工程管理資料數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )
    user = await check_user_perm(
        ["social-engineering-exercise-management-all-all"], credentials
    )
    try:
        try:
            contents = await file.read()
            result = (
                await validate_and_import_social_engineering_exercise_managements_xlsx(
                    contents, user.username
                )
            )
        except Exception as e:
            error_text = ""

            if isinstance(e, HTTPException):
                logger.error(f"讀取 Excel 檔案失敗: {e.detail}")
                error_text = e.detail
            else:
                logger.error(f"讀取 Excel 檔案失敗: {str(e)}")
                error_text = str(e)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"讀取 Excel 檔案失敗：{error_text}",
            )

        if result["error_rows"]:
            body = SocialEngineeringExerciseManagementImportResponse(
                system_msg_code=status.HTTP_400_BAD_REQUEST,
                system_msg="部分資料驗證失敗",
                timestamp=datetime.now(timezone.utc),
                data=SocialEngineeringExerciseManagementImport(
                    imported_count=result["imported_count"],
                    total_rows=result["total_rows"],
                    error_rows=result["error_rows"],
                ),
            ).model_dump()
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST, content=jsonable_encoder(body)
            )
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_IMPORT,
            data={
                "username": user.username,
                "imported_count": result["imported_count"],
                "total_rows": result["total_rows"],
                "error_rows": result["error_rows"],
            },
        )

        return SocialEngineeringExerciseManagementImportResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="匯入社交工程演練資料成功",
            timestamp=datetime.now(timezone.utc),
            data=SocialEngineeringExerciseManagementImport(
                imported_count=result["imported_count"],
                total_rows=result["total_rows"],
                error_rows=result["error_rows"],
            ),
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
    except Exception as e:
        error_text = ""

        if isinstance(e, HTTPException):
            logger.error(f"檔案匯入社交工程管理資料發生問題: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"檔案匯入社交工程管理資料發生問題: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"檔案匯入社交工程管理資料發生問題: {error_text}",
        )


@router.post(
    "/managements/export",
    name="social engineering exercise managements: export",
)
async def export_social_engineering_exercise_managements_data(
    request: SocialEngineeringExerciseManagementExportRequest,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user = await check_user_perm(
        ["social-engineering-exercise-management-all-all"], credentials
    )
    try:
        """匯出社交工程演練管理資料為 Excel 檔案"""
        # 獲取篩選條件和檔案類型
        file_type = request.file_type  # 從請求中獲取檔案類型

        # 取得社交工程資料
        result = await get_social_engineering_exercise_managements_service(
            keyword=request.keyword,
            year=request.year,
            authority_name=request.authority_name,
            authority_type=request.authority_type,
            is_fully_completed=request.is_fully_completed,
        )
        social_engineering_exercise_managements = result.get(
            "social_engineering_exercise_managements"
        )

        # 如果沒有資料，則返回404
        if len(social_engineering_exercise_managements) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="沒有找到符合條件的社交工程演練管理資料",
            )

        # 建立指定格式檔案
        file_buffer = export_social_engineering_exercise_management_file(
            social_engineering_exercise_managements, file_type, user.username
        )

        # 設定檔案名稱和副檔名
        timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
        file_extension = str(file_type).replace(".", "")  # 移除點號
        file_name = f"社交工程演練管理-{timestamp}.{file_extension}"

        # 設定適當的 Content-Disposition 標頭
        headers = {
            "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
        }

        # 根據檔案類型設定適當的媒體類型
        media_type = get_media_type_for_file_type(file_type)

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_EXPORT,
            data={
                "username": user.username,
                "file_type": file_type,
                "keyword": request.keyword,
                "year": request.year,
                "authority_name": request.authority_name,
                "authority_type": request.authority_type,
                "is_fully_completed": request.is_fully_completed,
            },
        )
        # 回傳檔案
        return StreamingResponse(
            file_buffer,
            media_type=media_type,
            headers=headers,
        )
    except HTTPException as e:
        logger.error(f"匯出社交工程演練管理資料時發生錯誤: {e.detail}")
        return {
            "system_msg_code": status.HTTP_400_BAD_REQUEST,
            "system_msg": f"匯出社交工程演練管理資料時發生錯誤: {e.detail}",
            "timestamp": datetime.now(timezone.utc),
        }
    except Exception as e:
        logger.error(f"匯出社交工程演練管理資料時發生錯誤: {str(e)}")
        return {
            "system_msg_code": status.HTTP_400_BAD_REQUEST,
            "system_msg": f"匯出社交工程演練管理資料時發生錯誤: {str(e)}",
            "timestamp": datetime.now(timezone.utc),
        }
