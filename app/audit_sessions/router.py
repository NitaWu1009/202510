import logging
import math
from datetime import date, datetime, timedelta, timezone
from functools import partial
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.audit_email.resources import fill_callback_url, get_mail_detail
from app.audit_email.schema import MailType
from app.committee.committee_graphql import get_next_committee_by_year
from app.core.config import MEDIA_DIR
from app.helper.auth import verify_hasura_token
from app.helper.code_generator import generate_secure_code, get_expiration_date
from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.graphql.client import get_gql_client
from app.helper.pagination import Pagination
from app.helper.utlis import get_current_year, get_dt_now_with_tz, get_roc_range
from app.observer.observer_graphql import get_next_observers_by_year
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.email_sender import send_email

from .audit_sessions_attachment import upload_attachment
from .audit_sessions_graphql import (
    check_access_code_exists,
    get_audit_sessions_by_year,
    insert_access_code,
    insert_session_next_committees,
    insert_session_next_observer,
    validate_and_import_audit_sessions_xlsx,
    verify_access_code,
)
from .recommendation_committees import get_recommendation_committees
from .recommendation_observers import get_recommendation_observers
from .recommendation_session import build_session_recommend_sort_key
from .schemas import (
    AccessCodeInput,
    AuditSessionCreate,
    AuditSessionFilter,
    AuditSessionObserverScore,
    AuditSessionObserverScores,
    AuditSessionRecommendationSchema,
    AuditSessionResponse,
    AuditSessionsImportResult,
    AuditSessionsPage,
    AuditSessionUpdate,
    FeedbackItem,
    InquiryType,
    SendInquiryMailInput,
)

router = APIRouter()
security = HTTPBearer()


@router.get(
    "",
    name="audit sessions: list audit sessions",
    response_model=AuditSessionsPage,
)
async def list_audit_sessions(
    pagination: Pagination = Depends(),
    filter: AuditSessionFilter = Depends(),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionsPage:
    """獲取稽核場次列表，支持分頁和過濾"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    # 建立過濾條件
    where_conditions = {}

    if filter.authority_id:
        where_conditions["authority_id"] = {"_eq": str(filter.authority_id)}

    if filter.authority_name:
        where_conditions["authority"] = {
            "authority_name": {"_ilike": f"%{filter.authority_name}%"}
        }

    if filter.status:
        where_conditions["status"] = {"_eq": filter.status}

    if filter.on_site_audit_date_from:
        where_conditions["on_site_audit_date"] = {
            "_gte": filter.on_site_audit_date_from.isoformat()
        }

    if filter.on_site_audit_date_to:
        if "on_site_audit_date" in where_conditions:
            where_conditions["on_site_audit_date"][
                "_lte"
            ] = filter.on_site_audit_date_to.isoformat()
        else:
            where_conditions["on_site_audit_date"] = {
                "_lte": filter.on_site_audit_date_to.isoformat()
            }

    if filter.ci_domain_id:
        where_conditions["ci_domain_id"] = {"_eq": str(filter.ci_domain_id)}

    if filter.audit_category_id:
        where_conditions["audit_category_id"] = {"_eq": str(filter.audit_category_id)}

    if filter.audit_method_id:
        where_conditions["audit_method_id"] = {"_eq": str(filter.audit_method_id)}

    if filter.audit_group_id:
        where_conditions["audit_group_id"] = {"_eq": str(filter.audit_group_id)}

    if filter.is_industry_control is not None:
        where_conditions["is_industry_control"] = {"_eq": filter.is_industry_control}

    if filter.is_tech_inspection is not None:
        where_conditions["is_tech_inspection"] = {"_eq": filter.is_tech_inspection}

    # 執行 GraphQL 查詢
    variables = {
        "limit": pagination.size,
        "offset": (pagination.page - 1) * pagination.size,
        "order_by": [{"created_at": "desc"}],
        "where": where_conditions,
    }

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/list_audit_sessions.gql", variables
        )

    # 準備分頁響應
    items = resp.get("audit_sessions", [])
    total = (
        resp.get("audit_sessions_aggregate", {}).get("aggregate", {}).get("count", 0)
    )
    pages = math.ceil(total / pagination.size) if total > 0 else 1

    return AuditSessionsPage(
        items=items,
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages,
    )


@router.post(
    "",
    name="audit sessions: create audit session",
    response_model=AuditSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_audit_session(
    audit_session: AuditSessionCreate,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionResponse:
    """創建新的稽核場次"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    user = _.get("user")

    # 準備參數
    object_data = audit_session.model_dump()

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/create_audit_session.gql", {"object": object_data}
        )

    created_audit_session = resp.get("insert_audit_sessions_one")

    # 記錄系統日誌
    await insert_logs_to_db(
        user_id=user.id, user_name=user.username, log_code=LogCode.AUDIT_SESSION_CREATE
    )

    return AuditSessionResponse(**created_audit_session)


@router.get(
    "/export",
    name="audit sessions: export",
)
async def export_audit_sessions(
    keyword: str = None,
    on_site_audit_date_start: date = None,
    on_site_audit_date_end: date = None,
    authority_id: UUID = None,
    audit_manager_id: UUID = None,
    security_level: str = None,
    property_name: str = None,
    sub_property_name: str = None,
    is_industry_control: bool = None,
    status_id: UUID = None,
    file_type: FileType = FileType.xlsx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出稽核場次"""
    # check perm
    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    search_query = {"is_deleted": {"_eq": False}}
    authority_query = {}

    if keyword:
        authority_query.update({"authority_name": {"_ilike": f"%{keyword}%"}})
    if security_level:
        authority_query.update({"security_level": {"_eq": security_level}})
    if property_name:
        authority_query.update({"property_name": {"_eq": property_name}})
    if sub_property_name:
        authority_query.update({"sub_property_name": {"_eq": sub_property_name}})
    if authority_query:
        search_query.update({"authority": authority_query})
    if audit_manager_id:
        search_query.update({"audit_manager_id": {"_eq": audit_manager_id}})
    if authority_id:
        search_query.update({"authority_id": {"_eq": authority_id}})
    if is_industry_control:
        search_query.update({"is_industry_control": {"_eq": is_industry_control}})
    if status_id:
        search_query.update({"status_id": {"_eq": status_id}})
    if on_site_audit_date_start and on_site_audit_date_end:
        search_query.update(
            {
                "created_at": {
                    "_gte": on_site_audit_date_start,
                    "_lte": on_site_audit_date_end,
                }
            }
        )
    elif on_site_audit_date_start or on_site_audit_date_end:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_EXPORT,
        )
        raise HasuraException(
            status_code=400,
            message="必須同時包含開始日期及結束日期",
        )
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_audit_sessions_by_condition.gql",
            {"where": search_query},
        )
        data = resp["audit_sessions"]
    # write excel
    table_title = [
        "ID",
        "受稽機關",
        "實地稽核日期",
        "技術檢測日期(起)",
        "技術檢測日期(迄)",
        "CI巡檢日期",
        "組別",
        "工控",
        "技檢",
        "CI領域",
        "稽核類型",
        "稽核方式",
        "稽核領隊",
        "場次負責人",
        "稽核地址(縣市)",
        "稽核地址(地區)",
        "稽核地址",
        "狀態",
        "觀察員",
        "稽核委員",
    ]
    table_data = []
    for d in data:
        observers = [
            session_observers["next_observer"]["name"]
            for session_observers in d["audit_session_next_observers"]
            if not session_observers["is_deleted"]
            and not session_observers["next_observer"]["is_deleted"]
        ]
        committees = [
            session_committees["next_committee"]["name"]
            for session_committees in d["audit_session_next_committees"]
            if not session_committees["is_deleted"]
            and not session_committees["next_committee"]["is_deleted"]
        ]
        table_data.append(
            [
                d["id"],
                d["authority"]["authority_name"],
                (
                    d["on_site_audit_date"].replace("-", "/")
                    if d["on_site_audit_date"]
                    else None
                ),
                (
                    d["tech_audit_start_date"].replace("-", "/")
                    if d["tech_audit_start_date"]
                    else None
                ),
                (
                    d["tech_audit_end_date"].replace("-", "/")
                    if d["tech_audit_end_date"]
                    else None
                ),
                d["ci_audit_date"].replace("-", "/") if d["ci_audit_date"] else None,
                d["audit_group"]["name"] if d["audit_group"] else None,
                "是" if d["is_industry_control"] else "否",
                "是" if d["is_tech_inspection"] else "否",
                d["ci_domain"]["name"] if d["ci_domain"] else None,
                d["audit_category"]["name"] if d["audit_category"] else None,
                d["audit_method"]["name"] if d["audit_method"] else None,
                d["audit_leader"]["name"] if d["audit_leader"] else None,
                d["auditor"]["name"] if d["auditor"] else None,
                d["meet_addr_city"],
                d["meet_addr_dist"],
                d["meet_addr_road"],
                d["audit_status"]["name"] if d["audit_status"] else None,
                "/\n".join(observers),
                "/\n".join(committees),
            ]
        )
    byte_file = generate_file_with_table(
        file_type, "稽核場次搜尋結果", table_title, table_data, username=user.username
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"稽核場次{file_type}")
        )
    }
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_EXPORT,
        data={
            "keyword": keyword,
            "on_site_audit_date_start": on_site_audit_date_start,
            "on_site_audit_date_end": on_site_audit_date_end,
            "authority_id": authority_id,
            "audit_manager_id": audit_manager_id,
            "security_level": security_level,
            "property_name": property_name,
            "sub_property_name": sub_property_name,
            "is_industry_control": is_industry_control,
            "status_id": status_id,
            "file_type": file_type,
        },
    )
    return StreamingResponse(byte_file, headers=headers)


@router.post(
    "/import",
    name="audit sessions: import audit sessiond from XLSX",
    response_model=AuditSessionsImportResult,
)
async def import_audit_sessions_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入稽核場次

    將 XLSX 檔案中的年度稽核委員資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位，標示「必填」者不可為空值：
    - ID：系統用欄位，若為新增資料請留空（非必填）
    - 受稽機關：必填
    - 實地稽核日期：必填
    - 技術檢測日期(起)：非必填
    - 技術檢測日期(迄)：非必填
    - CI巡檢日期：非必填
    - 組別：必填
    - 工控：非必填
    - 技檢：非必填
    - CI領域：必填
    - 稽核類型：必填
    - 稽核方式：必填
    - 稽核領隊：必填
    - 場次負責人：必填
    - 會員地址(縣市)：必填
    - 會員地址(地區)：必填
    - 會員地址：必填
    - 狀態：必填

    Returns:
        匯入結果，包含成功匯入的年度稽核委員數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # 驗證權限
    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    username = user.username

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_EXPORT,
    )
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        try:
            contents = await file.read()
            result = await validate_and_import_audit_sessions_xlsx(contents, username)
        except Exception as e:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.AUDIT_SESSION_IMPORT,
                extra_text=f"讀取 Excel 檔案失敗：{str(e)}",
            )
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_IMPORT,
            extra_text="匯入成功",
        )
        if result["error_rows"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AuditSessionsImportResult(
                    imported_count=result["imported_count"],
                    total_rows=result["total_rows"],
                    error_rows=result["error_rows"],
                ).model_dump(),
            )
        return AuditSessionsImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_IMPORT,
            extra_text="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
    except HTTPException as e:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_IMPORT,
            extra_text=e.detail,
        )
        raise
    except Exception as e:
        logging.error(f"Error importing next committees from XLSX: {e}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_IMPORT,
            extra_text=f"錯誤訊息: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )


@router.get(
    "/recommendations",
    name="audit sessions: ai recommendations",
    status_code=status.HTTP_200_OK,
    response_model=list[AuditSessionRecommendationSchema],
)
async def get_recommendations_audit_sessions(
    security_level: str | None = None,
    property_name: str | None = None,
    keyword: str | None = None,
    num: int | None = None,
    security_level_order: int | None = None,
    ci_audit_order: int | None = None,
    executive_yuan_order: int | None = None,
    easm_order: int | None = None,
    bad_audit_result_order: int | None = None,
    audit_interval_days_order: int | None = None,
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> list[AuditSessionRecommendationSchema]:
    """AI推薦受稽機關：
    - 根據責任等級、上級機關以中央機關優先、稽核間隔時間等條件進行排序
    - 可透過排序參數指定優先邏輯（例如 security_level_order=0 表示優先考慮）
    - 篩選條件若未輸入則以全部的機關推薦
    """
    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    query = {}
    if keyword:
        query.update({"authority_name": {"_ilike": f"%{keyword}%"}})
    if property_name:
        query.update({"property_name": {"_eq": f"{property_name}"}})
    if security_level:
        query.update({"security_level": {"_eq": f"{security_level}"}})

    next_year = get_current_year() + 1
    exists_audit_sessions = await get_audit_sessions_by_year(next_year)
    exists_audit_session_ids = [
        session["authority_id"] for session in exists_audit_sessions
    ]
    # get match authorities
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_authorities_by_conditions.gql", {"where": query}
        )
        authorities = resp["authorities"]

    next_recommendations_audit_sessions = []
    # generate all audit session
    for authority in authorities:
        audit_sessions = authority["audit_sessions"]
        audit_session = None
        for session in audit_sessions:
            if session["is_deleted"]:
                continue
            audit_session = session
            break

        if not audit_session:
            next_recommendations_audit_sessions.append(
                AuditSessionRecommendationSchema(
                    year=None,
                    authority_name=authority["authority_name"],
                    security_level=authority["security_level"],
                    property_name=authority["property_name"],
                    is_exists=False,
                    authority_id=authority["id"],
                )
            )
            continue
        next_recommendations_audit_sessions.append(
            AuditSessionRecommendationSchema(
                year=(
                    datetime.strptime(
                        audit_session["on_site_audit_date"], "%Y-%m-%d"
                    ).year
                    if audit_session["on_site_audit_date"]
                    else None
                ),
                authority_name=authority["authority_name"],
                security_level=authority["security_level"],
                property_name=authority["property_name"],
                is_exists=(
                    True if authority["id"] in exists_audit_session_ids else False
                ),
                authority_id=authority["id"],
            )
        )
    # get order condition
    fields = [
        "security_level_order",
        "ci_audit_order",
        "executive_yuan_order",
        "easm_order",
        "bad_audit_result_order",
        "audit_interval_days_order",
    ]

    order_dict = {}
    for field in fields:
        try:
            value = eval(field)
            if value is not None:
                order_dict[field] = value
        except NameError:
            pass
    # order audit session
    key_fn = partial(build_session_recommend_sort_key, order_dict=order_dict)
    next_recommendations_audit_sessions = sorted(
        next_recommendations_audit_sessions, key=key_fn
    )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_AI_AUDITEE,
        data={
            "security_level": security_level,
            "property_name": property_name,
            "keyword": keyword,
            "num": num,
            "security_level_order": security_level_order,
            "ci_audit_order": ci_audit_order,
            "executive_yuan_order": executive_yuan_order,
            "easm_order": easm_order,
            "bad_audit_result_order": bad_audit_result_order,
            "audit_interval_days_order": audit_interval_days_order,
        },
    )
    return next_recommendations_audit_sessions[:num]


@router.post(
    "/recommendations/committees",
    name="audit sessions: ai committees recommendations",
    status_code=status.HTTP_200_OK,
    response_model=Detail,
)
async def mark_recommendations_committees(
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """AI推薦稽核委員"""

    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    next_year = get_current_year() + 1
    try:
        session_committee_relation, _ = await get_recommendation_committees(next_year)
    except HTTPException as e:
        logging.error(f"推薦稽核委員發生錯誤: {e.detail=}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_AI_AUDIT,
            extra_text=f"推薦稽核委員發生錯誤: {e.detail=}",
            data={"next_year": next_year},
        )
        raise e
    except Exception as e:
        logging.error(f"推薦稽核委員發生錯誤: {e=}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_AI_AUDIT,
            extra_text=f"推薦稽核委員發生錯誤: {e=}",
            data={"next_year": next_year},
        )
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "推薦稽核委員發生錯誤"
        )
    update_session_committee = []
    for session_id, committee_ids in session_committee_relation.items():
        for committee_id in committee_ids:
            if isinstance(committee_id, dict):
                continue
            update_session_committee.append(
                {
                    "where": {
                        "year": {"_eq": next_year},
                        "audit_session_id": {"_eq": session_id},
                        "next_committees_id": {"_eq": committee_id},
                    },
                    "_set": {"is_ai_recommend": True, "is_selected": True},
                }
            )

    async with get_gql_client() as c:
        await c.execute(
            "app/audit_sessions/gql/update_session_next_committee_relationship.gql",
            {"updates": update_session_committee},
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_AI_AUDIT,
        data={
            "next_year": next_year,
            "update_session_committee": update_session_committee,
        },
        extra_text="AI標記成功",
    )
    return Detail(detail="AI標記成功")


@router.post(
    "/recommendations/observers",
    name="audit sessions: observers ai recommendations",
    status_code=status.HTTP_200_OK,
    response_model=Detail,
)
async def mark_recommendations_observers(
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """AI推薦觀察員"""
    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    next_year = get_current_year() + 1
    try:
        session_observer_relation, _ = await get_recommendation_observers(next_year)
    except HTTPException as e:
        logging.error(f"推薦觀察員發生錯誤: {e.detail=}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_AI_OBSERVER,
            extra_text=f"推薦觀察員發生錯誤: {e.detail=}",
            data={"next_year": next_year},
        )
        raise e
    except Exception as e:
        logging.error(f"推薦觀察員發生錯誤: {e=}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_AI_OBSERVER,
            extra_text=f"推薦觀察員發生錯誤: {e=}",
            data={"next_year": next_year},
        )
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "推薦觀察員發生錯誤")
    update_session_observer = []
    for session_id, observer_ids in session_observer_relation.items():
        for observer_id in observer_ids:
            if isinstance(observer_id, dict):
                continue
            update_session_observer.append(
                {
                    "where": {
                        "year": {"_eq": next_year},
                        "audit_session_id": {"_eq": session_id},
                        "next_observers_id": {"_eq": observer_id},
                    },
                    "_set": {"is_ai_recommend": True, "is_selected": True},
                }
            )
    print(f"{update_session_observer=}")
    async with get_gql_client() as c:
        await c.execute(
            "app/audit_sessions/gql/update_session_next_observer_relationship.gql",
            {"updates": update_session_observer},
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_AI_OBSERVER,
        extra_text="AI標記成功",
        data={
            "next_year": next_year,
            "update_session_observer": update_session_observer,
        },
    )
    return Detail(detail="AI標記成功")


@router.get(
    "/{audit_session_id}",
    name="audit sessions: get audit session",
    response_model=AuditSessionResponse,
)
async def get_audit_session(
    audit_session_id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionResponse:
    """根據ID獲取稽核場次"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_audit_session.gql",
            {"id": str(audit_session_id)},
        )

    audit_session = resp.get("audit_sessions_by_pk")

    if not audit_session:
        raise HTTPException(status_code=404, detail="稽核場次不存在")

    return AuditSessionResponse(**audit_session)


@router.get(
    "/observer/score",
    name="audit sessions: get observer score of audit session",
    response_model=AuditSessionObserverScores,
)
async def get_observer_score_of_audit_session(
    audit_session_id: UUID,
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionObserverScores:
    """取得場次觀察員評分"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_observer_score_feedback.gql",
            {"id": str(audit_session_id)},
        )

    audit_sessions = resp.get("audit_sessions")

    if not audit_sessions:
        raise HTTPException(status_code=404, detail="稽核場次不存在")

    for audit_session in audit_sessions:
        scores = audit_session.get("observer_scores")
        feedback_forms = audit_session.get("feedback_forms")
        observer_scores = []
        feedback_forms_mapping = {}
        for feedback_form in feedback_forms:
            if feedback_form["is_deleted"]:
                continue
            if feedback_form["editor_type"] != "observer":
                continue
            submission_date = (
                datetime.fromisoformat(feedback_form["updated_at"])
                .astimezone(timezone(timedelta(hours=8)))
                .date()
            )
            due_date = date.fromisoformat(
                audit_session["on_site_audit_date"]
            ) + timedelta(days=7)
            if due_date >= submission_date:
                continue
            feedback_forms_mapping.update(
                {
                    feedback_form["editor_id"]: FeedbackItem(
                        title="書審",
                        submission_date=submission_date,
                        due_date=due_date,
                    )
                }
            )
        feedback_user_ids = list(feedback_forms_mapping.keys())

        search_query = {"is_active": {"_eq": True}, "id": {"_in": feedback_user_ids}}
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/user/gql/get_user_by_condition.gql",
                {"where": search_query},
            )
            users = resp["user"]
        users_mapping = {user["id"]: user["username"] for user in users}
        new_feedback_forms_mapping = {}
        for k, v in feedback_forms_mapping.items():
            new_key = users_mapping.get(k)
            if not new_key:
                continue
            new_feedback_forms_mapping.update({new_key: v})
        for score in scores:
            next_observer = score["next_observer"]
            authority = next_observer.get("authority")
            item = new_feedback_forms_mapping.get(next_observer["email"])
            observer_scores.append(
                AuditSessionObserverScore(
                    id=score["id"],
                    name=next_observer["name"],
                    authority_name=authority["authority_name"] if authority else None,
                    score=score["score"],
                    objective_score=score["objective_score"],
                    items=[item] if item else [],
                )
            )

    return AuditSessionObserverScores(observer_scores=observer_scores)


@router.put(
    "/{audit_session_id}",
    name="audit sessions: update audit session",
    response_model=AuditSessionResponse,
)
async def update_audit_session(
    audit_session_id: UUID,
    audit_session: AuditSessionUpdate,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionResponse:
    """更新稽核場次"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    user = _.get("user")

    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/audit_sessions/gql/get_audit_session.gql",
            {"id": str(audit_session_id)},
        )

    if not check_resp.get("audit_sessions_by_pk"):
        raise HTTPException(status_code=404, detail="稽核場次不存在")

    # 準備更新的資料
    set_data = {k: v for k, v in audit_session.model_dump().items() if v is not None}

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/update_audit_session.gql",
            {"id": str(audit_session_id), "set": set_data},
        )

    updated_audit_session = resp.get("update_audit_sessions_by_pk")

    # 記錄系統日誌
    await insert_logs_to_db(
        user_id=user.id, user_name=user.username, log_code=LogCode.AUDIT_SESSION_UPDATE
    )

    return AuditSessionResponse(**updated_audit_session)


@router.delete(
    "/{audit_session_id}",
    name="audit sessions: delete audit session",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_audit_session(
    audit_session_id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> None:
    """刪除稽核場次"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    user = _.get("user")

    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/audit_sessions/gql/get_audit_session.gql",
            {"id": str(audit_session_id)},
        )

    if not check_resp.get("audit_sessions_by_pk"):
        raise HTTPException(status_code=404, detail="稽核場次不存在")

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        await c.execute(
            "app/audit_sessions/gql/delete_audit_session.gql",
            {"id": str(audit_session_id)},
        )

    # 記錄系統日誌
    await insert_logs_to_db(
        user_id=user.id, user_name=user.username, log_code=LogCode.AUDIT_SESSION_DELETE
    )


@router.post(
    "/file/upload",
    name="audit sessions: upload attachment",
    status_code=status.HTTP_201_CREATED,
    response_model=dict,
)
async def upload_file(
    type_id: UUID = Form(...),
    audit_sessions_id: UUID | None = Form(None),
    id: UUID | None = Form(None),
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Upload a PDF file for an audit session"""
    result = await upload_attachment(
        audit_sessions_id=audit_sessions_id,
        session_attachment_type_id=type_id,
        file=file,
        attachment_id=id,
        credentials=credentials,
    )
    return result


@router.get(
    "/file/{id}/download",
    name="audit sessions: download attachment file",
)
async def download_file(
    id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載附件"""

    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    # get attachment info
    async with get_gql_client() as client:

        # Update existing attachment
        result = await client.execute(
            "app/audit_sessions/gql/get_attachment_by_id.gql",
            {
                "id": id,
            },
        )
        attachment = result.get("audit_session_attachment_by_pk")

    if not attachment:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_FILE_DOWNLOAD,
            data={"id": id},
            extra_text="File not found from DB.",
        )
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")
    fpath = MEDIA_DIR / attachment["fpath"]
    if not fpath.exists():
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_FILE_DOWNLOAD,
            data={"id": id, "fpath": fpath},
            extra_text="File not found.",
        )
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
            quote(attachment["fname"])
        )
    }

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_FILE_DOWNLOAD,
        data={"id": id},
    )
    return StreamingResponse(file, headers=headers)


@router.post(
    "/inquires",
    name="audit sessions: send inquires",
)
async def send_inquires(
    request: SendInquiryMailInput,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """根據年份搜尋委員或觀察員列表，以及稽核場次列表，並發送詢問郵件"""
    # 檢查權限
    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    if request.year <= 1911:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="年份請大於1911",
        )
    logging.info(f"Sending inquiries for year: {request.year}, type: {request.type}")
    audit_sessions = await get_audit_sessions_by_year(
        request.year, request.audit_session_ids
    )
    logging.info(f"Found {len(audit_sessions)} audit sessions for year {request.year}")

    # 如果沒有稽核場次，返回錯誤
    if not audit_sessions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No audit sessions found for year {request.year}",
        )
    on_site_audit_dates = [
        datetime.fromisoformat(session["on_site_audit_date"])
        for session in audit_sessions
        if session["on_site_audit_date"]
    ]
    # 取得最小與最大日期
    min_date = min(on_site_audit_dates)
    max_date = max(on_site_audit_dates)
    roc_range = get_roc_range(min_date, max_date)
    sent_list, sent_emails = [], []

    # 根據類型處理委員或觀察員
    if request.type == InquiryType.next_committee:
        log_code = LogCode.AUDIT_SESSION_INQUIRES_COMMITTEE
        # 取得信件範本
        next_year = get_current_year() + 1
        mail_detail = await get_mail_detail(next_year, MailType.committee_session_query)
        # 獲取委員列表
        committees = await get_next_committee_by_year(request.year)

        # 為每個委員和稽核場次生成訪問代碼並發送郵件
        for committee in committees:
            email = committee["email"].strip() if committee["email"] else None
            # 生成安全唯一代碼
            code = generate_secure_code()

            # 檢查代碼是否已存在（額外安全措施）
            while await check_access_code_exists(code):
                # 如果代碼已存在，生成一個新代碼
                code = generate_secure_code()

            # 設定過期日期（30天後）
            expired_at = get_expiration_date(days=30)
            # 插入訪問代碼
            await insert_access_code(
                next_committee_id=committee["id"],
                code=code,
                expired_at=expired_at,
            )

            # 為每個稽核場次創建一個詢問
            for audit_session in audit_sessions:
                await insert_session_next_committees(
                    next_committee_id=committee["id"],
                    audit_session_id=audit_session["id"],
                    year=request.year,
                )

            # 發送電子郵件與訪問代碼
            is_sent = await send_email(
                recipient=email,
                subject=mail_detail.topic,
                subject_params={"year_season": roc_range},
                db_content=mail_detail.content,
                template_params=fill_callback_url(
                    {
                        "access_code": code,
                        "over_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                        "link_query_member_place": "",
                        "season": next_year - 1911,
                        "year_season": roc_range,
                    }
                ),
            )

            if is_sent:
                sent_list.append(committee)
                sent_emails.append(email)

    elif request.type == InquiryType.next_observer:
        log_code = LogCode.AUDIT_SESSION_INQUIRES_OBSERVER
        # 取得信件範本
        next_year = get_current_year() + 1
        mail_detail = await get_mail_detail(next_year, MailType.observer_session_query)
        # 獲取觀察員列表
        observers = await get_next_observers_by_year(request.year)
        # 為每個觀察員和稽核場次生成訪問代碼並發送郵件
        for observer in observers:
            email = observer["email"].strip() if observer["email"] else None
            # 生成安全唯一代碼
            code = generate_secure_code()

            # 檢查代碼是否已存在（額外安全措施）
            while await check_access_code_exists(code):
                # 如果代碼已存在，生成一個新代碼
                code = generate_secure_code()

            # 設定過期日期（30天後）
            expired_at = get_expiration_date(days=30)

            # 插入訪問代碼
            await insert_access_code(
                next_observer_id=observer["id"], code=code, expired_at=expired_at
            )
            # 為每個稽核場次創建一個詢問
            for audit_session in audit_sessions:
                await insert_session_next_observer(
                    next_observer_id=observer["id"],
                    audit_session_id=audit_session["id"],
                    year=request.year,
                )

            # 發送電子郵件與訪問代碼
            is_sent = await send_email(
                recipient=email,
                subject=mail_detail.topic,
                subject_params={"year_season": roc_range},
                db_content=mail_detail.content,
                template_params=fill_callback_url(
                    {
                        "access_code": code,
                        "over_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                        "link_query_observer_place": "",
                        "season": next_year - 1911,
                        "year_season": roc_range,
                    }
                ),
            )
            if is_sent:
                sent_list.append(observer)
                sent_emails.append(email)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid type. Must be 'next_committee' or 'next_observer'",
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={**request.model_dump(), "sent_list": sent_list},
        extra_text="場次詢問發送成功",
    )
    return {"status_code": 200, "data": sent_list}


@router.post(
    "/verify/access_code",
    name="audit sessions: verify access code",
)
async def verify_access_code_endpoint(
    body: AccessCodeInput,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """驗證訪問代碼的有效性"""
    # 檢查權限
    await check_user_perm(["audit-session-management-all-all"], credentials)

    # 驗證訪問代碼
    is_valid = await verify_access_code(code=body.code)

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="訪問代碼無效或已過期"
        )

    return {
        "status_code": 200,
        "detail": {
            "next_committee": is_valid.get("next_committee"),
            "next_observer": is_valid.get("next_observer"),
        },
    }
