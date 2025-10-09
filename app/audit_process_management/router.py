import logging
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.utlis import get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.authority_service import get_authority_by_id
from app.utils.cronjob_service import create_audit_control_reminder_mail_schedule_job
from app.utils.file_service import (
    export_central_authority_audit_process_management_task_file,
)
from app.utils.schema import UserRole
from app.utils.user_service import get_user_by_id

logger = logging.getLogger(__name__)

from .mail import (
    send_audit_control_notification_to_authority_by_audit_session_id_and_tasks,
)
from .schema import (
    CentralAuthorityContralTaskExportRequest,
    CreateAuditProcessManagementTasksResponse,
    GetAuditProcessManagementImprovementEntryHistoryResponse,
    GetAuditProcessManagementTaskDataResponse,
    GetAuditProcessManagementTasksResponse,
    HasuraCreateAuditProcessManagementTasksReq,
    HasuraGetAuditProcessManagementDataReq,
    HasuraGetAuditProcessManagementImprovementEntryHistoryReq,
    HasuraReControlAuditProcessManagementTasksReq,
    HasuraSendToAuditControlNotificationsArgsReq,
    HasuraUpsertAuditProcessManagementDataReq,
    ReControlAuditProcessManagementTasksResponse,
    SendToAuditControlNotificationsResponse,
    UpsertAuditProcessManagementTaskDataResponse,
)
from .task import (
    create_audit_process_management_status_service,
    create_audit_process_management_task_service,
    get_audit_process_management_improvement_entry_history_by_id_service,
    get_audit_process_management_tasks_service,
    get_control_task_admin_view_service,
    get_control_task_authority_view_service,
    get_control_task_central_review_service,
    get_control_task_higher_review_service,
    get_prepare_creating_audit_process_management_task_service,
    re_control_audit_process_management_task_service,
    update_audit_process_management_task_by_id,
    upsert_audit_process_management_improvement_entries_service,
    upsert_authority_audit_process_management_improvement_entries_service,
    upsert_central_authority_audit_process_management_improvement_entries_service,
    upsert_higher_authority_audit_process_management_improvement_entries_service,
)

router = APIRouter()

security = HTTPBearer()


@router.post(
    "/tasks",
    name="audit process management:create task",
    response_model=CreateAuditProcessManagementTasksResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_audit_process_management_task(
    req: HasuraCreateAuditProcessManagementTasksReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CreateAuditProcessManagementTasksResponse:
    """
    處理 Hasura action，當 管考作業新增管考的時候會打這支 action
    1. 從稽核場次和機關中取出新增管考作業需要的相關欄位
    2. 新增管考作業
    3. 新增管考狀態
    4. 更新 audit_process_management_task 的 audit_process_management_status_id
    5. 寄管考通知信
    6. 準備回傳給前端的資料結構
    Args:
        HasuraCreateAuditProcessManagementTasksReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        CreateAuditProcessManagementTasksResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 audit_process_management_tasks這個欄位和
    Raises:
        HTTPException: 如果處理過程中發生處理新增管考作業失敗，將返回 500 狀態碼。
    """
    user = await check_user_perm(["audit-process-all-all"], credentials)
    try:
        authorities = req.input.authorities

        created_audit_process_management_tasks = []

        for authority in authorities:
            try:
                # 從稽核場次和機關中取出新增管考作業需要的相關欄位
                creating_audit_process_management_task = (
                    await get_prepare_creating_audit_process_management_task_service(
                        audit_session_id=str(authority.audit_session_id),
                        authority_id=str(authority.id),
                        audit_date=req.input.audit_date,
                        fill_date_from=req.input.fill_date_from,
                        fill_date_to=req.input.fill_date_to,
                    )
                )

                # 新增管考作業
                created_audit_process_management_task = (
                    await create_audit_process_management_task_service(
                        creating_audit_process_management_task
                    )
                )

                # 建立稽核管考稽催信的 job
                await create_audit_control_reminder_mail_schedule_job(
                    resource_id=created_audit_process_management_task.get("id"),
                    calculate_date=created_audit_process_management_task.get(
                        "fill_date_to"
                    ),
                    payload={},
                )

                # 新增管考狀態
                created_audit_process_management_status = (
                    await create_audit_process_management_status_service(
                        {
                            "audit_session_id": str(authority.audit_session_id),
                            "audit_process_management_task_id": str(
                                created_audit_process_management_task["id"]
                            ),
                        }
                    )
                )

                # 更新 audit_process_management_task 的 audit_process_management_status_id
                updated_audit_process_management_task = await update_audit_process_management_task_by_id(
                    id=created_audit_process_management_task["id"],
                    updating_audit_process_management_task={
                        "audit_process_management_status_id": created_audit_process_management_status[
                            "id"
                        ]
                    },
                )

                created_audit_process_management_tasks.append(
                    updated_audit_process_management_task
                )

                await insert_logs_to_db(
                    user_id=user.id,
                    user_name=user.username,
                    log_code=LogCode.EXAMINATION_ASSIGNMENTS_ADD,
                    data={"username": user.username},
                )

                # 寄管考通知信
                await send_audit_control_notification_to_authority_by_audit_session_id_and_tasks(
                    audit_process_management_tasks=created_audit_process_management_tasks,
                )

                await insert_logs_to_db(
                    user_id=user.id,
                    user_name=user.username,
                    log_code=LogCode.EXAMINATION_ASSIGNMENTS_SEND,
                    data={"username": user.username},
                )

            except Exception as e:
                logger.error(f"新增管考作業發生問題: {e}")
        return CreateAuditProcessManagementTasksResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="新增管考作業成功 和 新增管考狀態成功",
            timestamp=datetime.now(timezone.utc),
            data=created_audit_process_management_tasks,
        )
    except Exception as e:
        logger.error(f"建立管考作業資料時發生錯誤: {e}")
        return CreateAuditProcessManagementTasksResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"建立管考作業資料失敗: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/tasks",
    name="audit process management:get tasks",
    response_model=GetAuditProcessManagementTasksResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_process_management_tasks(
    page_type: str,
    year: int = None,
    authority_name: str = None,
    property_name: str = None,
    highter_name: str = None,
    central_name: str = None,
    audited_superior_agency_review_status: int = None,
    audited_competent_authority_review_status: int = None,
    audited_process_status: int = None,
    is_num_of_keep_trace_bigger_zero: bool = None,
    page: int = 1,
    page_num: int = 10,
    sort_order: str = "desc",
    sort_by: str = "year",
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditProcessManagementTasksResponse:
    """
    處理 Hasura action，進入管考作業 > 管考列表的時候會打這支 action
    1. 把查詢參數帶進去 get_audit_process_management_tasks，會取得整理好的結構
    Args:
        page_type
            all
            fill
            higher_review
            central_review
        year
        authority_name
        property_name
        highter_name
        central_name
        audited_superior_agency_review_status
        audited_competent_authority_review_status
        audited_process_status
        page
        page_num
        sort_order
            desc
            asc
        sort_by
            year -> 年度
            audit_date -> 管考日期
            fill_date_from -> 填寫日期起始
            on_site_audit_date -> 實地稽核日期 (場次時間)
            authority_name -> 機關名稱
            highter_name -> 上級機關名稱
            central_name -> 主管機關名稱
            property_name -> 受稽機關屬性
            num_of_not_filled -> 未填寫數量
            num_of_keep_trace -> 持續追蹤數量
            audited_superior_agency_review_status -> 受稽上級機關審核狀態
            audited_competent_authority_review_status -> 受稽主管機關審核狀態
            audited_process_status -> 稽核管考狀態
        _ (Depends): 用於驗證 Hasura 模型的依賴
    Returns:
        GetAuditProcessManagementTasksResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含 audit_process_management_tasks, page_total, page
    Raises:
        HTTPException: 如果 query過程中有發生錯誤，將返回 500 狀態碼。
    """
    user = None
    await check_user_perm(
        [
            "audit-process-all-all",
            "audit-process-fill-all-all",
            "audit-process-higher-review-all-all",
            "audit-process-central-review-all-all",
        ],
        credentials,
    )
    try:
        if page_type == "all":
            user = await check_user_perm(["audit-process-all-all"], credentials)
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.EXAMINATION_ASSIGNMENTS_QUERY,
                data={"username": user.username},
            )
        elif page_type == "fill":  # 機關填寫
            user = await check_user_perm(["audit-process-fill-all-all"], credentials)

            if not user.is_admin:
                queried_user = await get_user_by_id(user.id)
                authority = await get_authority_by_id(queried_user.get("authority_id"))
                authority_name = authority.get("authority_name")
        elif page_type == "higher_review":  # 上級機關審核
            user = await check_user_perm(
                ["audit-process-higher-review-all-all"], credentials
            )
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.CENTRAL_AUTHORITY_REVIEW_QUERY,
                data={"username": user.username},
            )

            if not user.is_admin:
                queried_user = await get_user_by_id(user.id)
                authority = await get_authority_by_id(queried_user.get("authority_id"))
                authority_type = authority.get("authority_type")
                query_name = authority.get("authority_name")
                if (
                    authority_type == "公務機關"
                ):  # type_name 公務機關 -> 鎖定 higher_name _eq authority_name
                    highter_name = query_name
                else:  # type_name 非公務機關 -> 鎖定 central_name _eq authority_name
                    central_name = query_name
        else:  # page_type == "central_review" # 主管機關審核
            user = await check_user_perm(
                ["audit-process-central-review-all-all"], credentials
            )
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.COMPETENT_AUTHORITY_REVIEW_QUERY,
                data={"username": user.username},
            )

        order_by = []
        if sort_by not in [
            "audited_superior_agency_review_status",
            "audited_competent_authority_review_status",
            "audited_process_status",
        ]:
            order_by = [{sort_by: sort_order}]
        else:
            order_by = [{"audit_process_management_status": {sort_by: sort_order}}]

        result = await get_audit_process_management_tasks_service(
            year=year,
            authority_name=authority_name,
            property_name=property_name,
            highter_name=highter_name,
            central_name=central_name,
            audited_superior_agency_review_status=audited_superior_agency_review_status,
            audited_competent_authority_review_status=audited_competent_authority_review_status,
            audited_process_status=audited_process_status,
            is_num_of_keep_trace_bigger_zero=is_num_of_keep_trace_bigger_zero,
            page=page,
            page_num=page_num,
            order_by=order_by,
        )

        return GetAuditProcessManagementTasksResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢管考作業列表成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        page = "管考作業"
        if page_type == "fill":
            page = "機關填寫"
        elif page_type == "higher_review":
            page = "上級/中央目的事業主管機關審核"
        elif page_type == "central_review":
            page = "主管機關審核"
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得{page}列表資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得{page}列表資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetAuditProcessManagementTasksResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"取得{page}列表資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
            data={"page": 0, "page_total": 0, "audit_process_management_tasks": []},
        )


@router.get(
    "/task",
    name="audit process management:get audit process management task data",
    response_model=GetAuditProcessManagementTaskDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_process_management_task_data(
    req: HasuraGetAuditProcessManagementDataReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditProcessManagementTaskDataResponse:
    """
    處理 Hasura action，當機關填寫、主管/上級機關審核點選執行 action
    1. 該頁面需要獲取四筆 `audit_process_management_status`、`onsite_audit_score_entry`、`onsite_audit_document_entry`及`technical_inspection_entry`的資料。
    2. 根據 `audit_session_id`，查詢 get_onsite_audit_score_entries_by_audit_session_id。
    3. 接者透過 `audit_session_id` 查詢 `onsite_audit_document_entry`、`technical_inspection_entry`以及onsite_audit_score_entry 的資料。
    4. 準備回傳給前端的資料結構
    Args:
        HasuraCreateAuditProcessManagementTasksReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditProcessManagementTaskDataResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含`audit_process_management_status_entry`、`audit_process_management_task_id`、`onsite_audit_document_entry`、`onsite_audit_score_entry`及`technical_inspection_entry`的資料。
    Raises:
        HTTPException: 如果處理過程中發生處理稽核重點產製失敗，將返回 500 狀態碼。
    """
    audit_process_management_task_id = (
        req.input.audit_process_management_task_id
    )  # 管考場次ID
    user_role = (
        req.input.user_role
    )  # 管考角色(ex. 機關、主管機關、上級機關)用來判斷需要回傳哪些資訊
    try:
        if user_role == UserRole.admin:  # 管考作業
            page = "管考作業 > 填寫"
            await check_user_perm(["audit-process-all-all"], credentials)
            result = await get_control_task_admin_view_service(
                audit_process_management_task_id=audit_process_management_task_id,
            )
        elif user_role == UserRole.authority:  # 機關填寫
            page = "機關填寫 > 填寫"
            await check_user_perm(["audit-process-fill-all-all"], credentials)
            result = await get_control_task_authority_view_service(
                audit_process_management_task_id=audit_process_management_task_id,
            )
        elif user_role == UserRole.higher_authority:  # 上級機關審核
            page = "上級機關審核 > 審核"
            await check_user_perm(["audit-process-higher-review-all-all"], credentials)
            result = await get_control_task_higher_review_service(
                audit_process_management_task_id=audit_process_management_task_id,
            )
        else:  # 主管機關審核
            page = "主管機關審核 > 審核"
            await check_user_perm(["audit-process-central-review-all-all"], credentials)
            result = await get_control_task_central_review_service(
                audit_process_management_task_id=audit_process_management_task_id,
            )
        return GetAuditProcessManagementTaskDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg=f"獲取{page}資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        page = "管考作業 > 填寫"
        if user_role == UserRole.authority:  # 機關填寫
            page = "機關填寫 > 填寫"
        elif user_role == UserRole.higher_authority:  # 上級機關審核
            page = "上級機關審核 > 審核"
        elif user_role == UserRole.central_authority:  # 主管機關
            page = "主管機關審核 > 審核"
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"處理{page}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"處理{page}資料時發生錯誤: {str(e)}")
            error_text = str(e)
        return GetAuditProcessManagementTaskDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理{page}資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/task/submit",
    name="audit process management tasks:update task",
    response_model=UpsertAuditProcessManagementTaskDataResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upsert_audit_process_management_task_data(
    req: HasuraUpsertAuditProcessManagementDataReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UpsertAuditProcessManagementTaskDataResponse:
    """
    處理 Hasura action，當機關填寫、主管/上級機關審核點選送出執行 action
    1. 依照前端post資料，更新相對應的管考作業資料及狀態。
    2. 根據 `audit_session_id`，查詢 get_onsite_audit_score_entries_by_audit_session_id。
    3. 接者透過 `audit_session_id` 查詢 `onsite_audit_document_entry`、`technical_inspection_entry`以及onsite_audit_score_entry 的資料。
    4. 準備回傳給前端的資料結構
    Args:
        HasuraCreateAuditProcessManagementTasksReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        UpsertAuditProcessManagementTaskDataResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件，裡面包含`audit_process_management_status_entry`、`audit_process_management_task_id`、`onsite_audit_document_entry`、`onsite_audit_score_entry`及`technical_inspection_entry`的資料。
    Raises:
        HTTPException: 如果處理過程中發生處理稽核重點產製失敗，將返回 500 狀態碼。
    """
    audit_process_management_task_id = (
        req.input.audit_process_management_task_id
    )  # 管考狀態ID
    is_completed = req.input.is_completed  # 是否送出
    authority_note = req.input.authority_note  # 對機關註解
    audit_process_management_improvement_entries = (
        req.input.audit_process_management_improvement_entries
    )  # 管考作業 > 機關填寫
    audit_process_management_improvement_entry_review = (
        req.input.audit_process_management_improvement_entry_review
    )  # 管考作業 > 機關審核
    audit_process_management_task_agencies = (
        req.input.audit_process_management_task_agencies
    )  # 管考作業 > 機關聯絡人
    user_role = (
        req.input.user_role
    )  # admin: 管考作業、authority：機關填寫、higher_authority：上級機關審核、central_authority：主管機關審核
    page = "管考作業"
    if user_role == UserRole.authority:
        page = "機關填寫"
    elif user_role == UserRole.higher_authority:
        page = "上級機關審核"
    elif user_role == UserRole.central_authority:
        page = "主管機關審核"
    try:
        if user_role == UserRole.admin:
            user = await check_user_perm(["audit-process-all-all"], credentials)
            result = await upsert_audit_process_management_improvement_entries_service(
                audit_process_management_task_id=audit_process_management_task_id,
                is_completed=is_completed,
                authority_note=authority_note,
                audit_process_management_task_agencies=audit_process_management_task_agencies,
            )
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.EXAMINATION_ASSIGNMENTS_EDIT,
                data={"username": user.username},
            )
        elif user_role == UserRole.authority:
            user = await check_user_perm(["audit-process-fill-all-all"], credentials)
            if user.is_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="admin禁止操作",
                )
            result = await upsert_authority_audit_process_management_improvement_entries_service(
                audit_process_management_task_id=audit_process_management_task_id,
                is_completed=is_completed,
                audit_process_management_improvement_entries=audit_process_management_improvement_entries,
            )
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.AGENCY_SUBMISSION_EDIT,
                data={"username": user.username},
            )
        elif user_role == UserRole.higher_authority:
            user = await check_user_perm(
                ["audit-process-higher-review-all-all"], credentials
            )
            if user.is_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="admin禁止操作",
                )
            result = await upsert_higher_authority_audit_process_management_improvement_entries_service(
                audit_process_management_task_id=audit_process_management_task_id,
                is_completed=is_completed,
                audit_process_management_improvement_entry_review=audit_process_management_improvement_entry_review,
            )
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.CENTRAL_AUTHORITY_REVIEW_EDIT,
                data={"username": user.username},
            )
        else:
            user = await check_user_perm(
                ["audit-process-central-review-all-all"], credentials
            )
            result = await upsert_central_authority_audit_process_management_improvement_entries_service(
                audit_process_management_task_id=audit_process_management_task_id,
                is_completed=is_completed,
                audit_process_management_improvement_entry_review=audit_process_management_improvement_entry_review,
            )
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.COMPETENT_AUTHORITY_REVIEW_EDIT,
                data={"username": user.username},
            )
        return UpsertAuditProcessManagementTaskDataResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg=f"更新{page}資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"更新{page}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"更新{page}資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return UpsertAuditProcessManagementTaskDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理{page}資料失敗: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/tasks/re-control",
    name="audit process management: re-control tasks",
    response_model=ReControlAuditProcessManagementTasksResponse,
    status_code=status.HTTP_201_CREATED,
)
async def re_control_audit_process_management_task(
    req: HasuraReControlAuditProcessManagementTasksReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> ReControlAuditProcessManagementTasksResponse:
    """
    處理 Hasura action，當 再管考 modal新增再管考的時候會打這支 action
    1. 根據 audit_process_management_status_id 撈出最新一筆 audit_process_management_status
    2. 建立一筆最新的管考狀態 audit_process_management_status
    3. 更新 audit_process_management_task 的 audit_process_management_status_id
    4.1 根據 audit_process_management_task_id and self_evaluation == 2(keep_trace) 撈出 audit_process_management_improvement_entries ，並依據 created_at desc 排序
    4.2 每一個 document_entry_id 只撈出各自的最新一筆資料
    5. 再管考需 duplicate前次管考底下持續追蹤的 entry，但 status_id 是第二動建立的 status
    6. 回傳成功再管考的 audit_process_management_task 陣列
    Args:
        HasuraCreateAuditProcessManagementTasksReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        ReControlAuditProcessManagementTasksResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳成功再管考的列表，[AuditProcessManagementTask]
    Raises:
        HTTPException: 如果處理過程中發生處理再管考作業失敗，將返回 500 狀態碼。
    """
    user = await check_user_perm(["audit-process-all-all"], credentials)
    try:
        audit_process_management_tasks = req.input.audit_process_management_tasks

        re_controled_audit_process_management_tasks = []

        for audit_process_management_task in audit_process_management_tasks:
            task_id = str(audit_process_management_task.id)
            status_id = str(
                audit_process_management_task.audit_process_management_status_id
            )
            fill_date_from = audit_process_management_task.fill_date_from
            fill_date_to = audit_process_management_task.fill_date_to
            audit_date = audit_process_management_task.audit_date

            # 1. 根據 audit_process_management_task_id 撈出最新一筆 audit_process_management_status
            re_controled_audit_process_management_task = (
                await re_control_audit_process_management_task_service(
                    audit_process_management_task_id=task_id,
                    audit_process_management_status_id=status_id,
                    fill_date_from=fill_date_from,
                    fill_date_to=fill_date_to,
                    audit_date=audit_date,
                )
            )

            re_controled_audit_process_management_tasks.append(
                re_controled_audit_process_management_task
            )
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.EXAMINATION_ASSIGNMENTS_AGAIN_ADD,
            data={"username": user.username},
        )

        return CreateAuditProcessManagementTasksResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="再管考作業成功執行",
            timestamp=datetime.now(timezone.utc),
            data=re_controled_audit_process_management_tasks,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"建立再管考作業資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"建立再管考作業資料時發生錯誤: {str(e)}")
            error_text = str(e)
        return CreateAuditProcessManagementTasksResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"建立再管考作業資料時發生錯誤: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/email/audit-control-notification/send",
    name="audit process management task: audit control notification mail",
    response_model=SendToAuditControlNotificationsResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_audit_control_notification_mail(
    req: HasuraSendToAuditControlNotificationsArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> SendToAuditControlNotificationsResponse:
    """
    Action事件，當用戶進到管考作業 > 選擇管考之後按下通知信前端打Webhook給Hasura執行寄信動作。
    1. 該 action 會先撈信件內容 和 根據 audit_session -> authority and audit_process_management_task參數去組信件內容。
    2. 有成功寄出的管考通知被填入回傳結構中的 data 中
    Args:
        req (HasuraSendToAuditControlNotificationsArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        SendToAuditControlNotificationsResponse: 回傳 system_msg_code、system_msg、timestamp 和 data
    Raises:
        HTTPException: 如果處理過程中發生處理寄信失敗則回傳 500。
    """
    try:
        await check_user_perm(["audit-process-all-all"], credentials)
        results = await send_audit_control_notification_to_authority_by_audit_session_id_and_tasks(
            audit_process_management_tasks=req.input.audit_process_management_tasks,
        )

        return SendToAuditControlNotificationsResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="寄信通知管考機關填寫成功",
            timestamp=datetime.now(timezone.utc),
            data=results,
        )
    except Exception as e:
        logger.error(f"處理寄信通知管考機關填寫時發生錯誤: {e}")
        return SendToAuditControlNotificationsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理寄信通知管考機關填寫失敗: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/improvement-entry/history",
    name="audit process management:get audit process management improvement entry history datas",
    response_model=GetAuditProcessManagementImprovementEntryHistoryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_process_management_task_improvement_entry_history_by_id(
    req: HasuraGetAuditProcessManagementImprovementEntryHistoryReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditProcessManagementImprovementEntryHistoryResponse:
    """
    處理 Hasura action，點選待改善項目的歷史紀錄時執行 action
    1. 該頁面需要會根據 id 去取得 document_entry_id and document_entry_type 來判斷是技術檢測還是實地稽核，以此來分路
    2. 回傳結構會組成 topic and histories 分別對應歷史紀錄的上面和下面區塊。
    3. 準備回傳給前端的資料結構
    Args:
        HasuraGetAuditProcessManagementImprovementEntryHistoryReq: 包含 Hasura action定義的 request。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditProcessManagementImprovementEntryHistoryResponse: 包含
            - system_msg_code: 回傳 request訊息代碼,
            - system_msg: 回傳操作哪些內容,
            - timestamp: 回傳時間戳記
            - data: 回傳dict物件 topic and histories。
    Raises:
        HTTPException: 如果處理過程中發生處理取得待改善項目歷史紀錄失敗，將返回 500 狀態碼。
    """
    try:
        await check_user_perm(
            [
                "audit-process-all-all",
                "audit-process-fill-all-all",
                "audit-process-higher-review-all-all",
                "audit-process-central-review-all-all",
            ],
            credentials,
        )
        result = (
            await get_audit_process_management_improvement_entry_history_by_id_service(
                id=str(req.input.id),
            )
        )
        return GetAuditProcessManagementImprovementEntryHistoryResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取待改善項目歷史紀錄資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        logger.error(f"處理待改善項目歷史紀錄資料時發生錯誤: {e}")
        return GetAuditProcessManagementImprovementEntryHistoryResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理待改善項目歷史紀錄資料失敗: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/central_authority/export",
    name="audit process management: export central authority review list",
)
async def export_central_authority_review_data(
    request: CentralAuthorityContralTaskExportRequest,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出主管機關審核資料為 Excel 檔案"""
    await check_user_perm(["audit-process-central-review-all-all"], credentials)
    query = {
        "is_deleted": {"_eq": False},
    }
    # 獲取篩選條件和檔案類型
    file_type = request.file_type  # 從請求中獲取檔案類型

    if request.year:
        query.update({"year": {"_eq": request.year}})
    if request.authority_name:
        query.update({"authority_name": {"_eq": request.authority_name}})
    if request.highter_name:
        query.update({"highter_name": {"_eq": request.highter_name}})
    if request.central_name:
        query.update({"central_name": {"_eq": request.central_name}})

    # 取得管考資料
    result = await get_audit_process_management_tasks_service(
        order_by=[{"year": "desc"}],
        year=request.year,
        authority_name=request.authority_name,
        highter_name=request.highter_name,
        central_name=request.central_name,
        page=request.page,
        page_num=request.page_num,
    )
    audit_process_management_tasks = result.get("audit_process_management_tasks")

    # 如果沒有資料，則返回404
    if len(audit_process_management_tasks) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="沒有找到符合條件的主管機關審核",
        )

    # 取得請求的用戶名稱，用於 PDF 浮水印
    username = ""

    # 建立指定格式檔案
    file_buffer = export_central_authority_audit_process_management_task_file(
        audit_process_management_tasks, file_type, username
    )

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"主管機關審核資料庫-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    # 回傳檔案
    return StreamingResponse(
        file_buffer,
        media_type=media_type,
        headers=headers,
    )
