"""
Pre Audit Prepare Mail information
"""

import logging
import math
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.graphql.client import get_flexible_gql_client, get_gql_client
from app.oidc.auth import check_user_perm
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.audit_session_service import get_audit_session_authority_type
from app.utils.auto_generate_gql_service import generate_get_query
from app.utils.document_service import (
    get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type,
    get_editor_pre_notification_fill_status_by_audit_session_id,
)
from app.utils.user_service import (
    get_committee_dimension,
    get_effective_user,
    get_effective_user_list,
    get_observation_dimension,
    get_observer_dimension,
)

from .schemas import (
    AuditSessionsData,
    PreNotificationPageType,
    PreNotificationRecipientsData,
    PreNotificationUserFillingData,
)

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def get_pre_audit_notification_audit_sessions_admin_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict], email: str
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/pre_audit_notification/gql/get_pre_audit_notifications_admin.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
            },
        )
    audit_sessions = resp.get("audit_sessions", [])
    count = resp.get("audit_sessions_aggregate")
    for audit_session in audit_sessions:
        audit_session["role"] = ["admin"]
        audit_session_next_committees = audit_session.get(
            "audit_session_next_committees", []
        )
        audit_session_next_observers = audit_session.get(
            "audit_session_next_observers", []
        )
        if len(audit_session_next_committees) > 0:
            for _next_committee in audit_session_next_committees:
                if _next_committee.get("next_committee").get("email") != email:
                    continue
                if (
                    _next_committee.get("type") == "committee"
                    and "committee" not in audit_session["role"]
                ):
                    audit_session["role"].append("committee")
                elif (
                    _next_committee.get("type") == "visitor"
                    and "observation" not in audit_session["role"]
                ):
                    audit_session["role"].append("observation")
        elif len(audit_session_next_observers) > 0:
            for _next_observer in audit_session_next_observers:
                if _next_observer.get("next_observer").get("email") != email:
                    continue
                if "observer" not in audit_session["role"]:
                    audit_session["role"].append("observer")

    return {"audit_sessions": audit_sessions, "count": count}


async def get_pre_audit_notification_audit_sessions_otp_page_service(
    search_query: dict,
    limit: int,
    offset: int,
    order_by: list[dict],
    next_committee_id: UUID,
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/pre_audit_notification/gql/get_pre_audit_notifications_otp.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
                "next_committee_id": next_committee_id,
            },
        )
    audit_sessions = resp.get("audit_sessions", [])
    count = resp.get("audit_sessions_aggregate")
    for audit_session in audit_sessions:
        audit_session["role"] = ["committee"]

    return {"audit_sessions": audit_sessions, "count": count}


async def get_pre_audit_notification_audit_sessions_sso_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict], email: str
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/pre_audit_notification/gql/get_pre_audit_notifications_sso.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
                "email": email,
            },
        )
    audit_sessions = resp.get("audit_sessions", [])
    count = resp.get("audit_sessions_aggregate")
    for audit_session in audit_sessions:
        audit_session_next_committees = audit_session.get(
            "audit_session_next_committees", []
        )
        audit_session_next_observers = audit_session.get(
            "audit_session_next_observers", []
        )
        if len(audit_session_next_committees) > 0:
            audit_session["role"] = ["observation"]
        elif len(audit_session_next_observers) > 0:
            audit_session["role"] = ["observer"]
        else:
            logger.error("該稽核場次沒有觀摩人員 或 觀察員")
            audit_session["role"] = ["no_one"]

    return {"audit_sessions": audit_sessions, "count": count}


async def get_pre_audit_notification_audit_sessions_page_service(
    limit: int,
    offset: int,
    sort_order: str = "desc",
    sort_by: str = "on_site_audit_date",
    authority_name: str | None = None,
    higher_name: str | None = None,
    central_name: str | None = None,
    keyword: str | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionsData:
    """
    列出符合條件的稽核場次
    Args:
        limit (int): 分頁限制數量，最少要帶 1。
        offset (int): 分頁偏移量。
        order_by (str): 排序條件，格式為 "key.direction"。
        authority_name (str | None): 機關名稱過濾條件。
        higher_name (str | None): 上一級機關名稱過濾條件。
        central_name (str | None): 中央機關名稱過濾條件。
    Returns:
        list[dict]: 包含符合條件的稽核場次資料。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    # 1. 處理查詢條件
    search_query = {"is_deleted": {"_eq": False}}
    authority_query = {}
    if authority_name:
        authority_query.update({"authority_name": {"_eq": authority_name}})
    if higher_name:
        authority_query.update({"highter_name": {"_eq": higher_name}})
    if central_name:
        authority_query.update({"central_name": {"_eq": central_name}})
    if authority_query:
        search_query.update({"authority": authority_query})

    order_by = []
    if sort_by not in [
        "authority_name",
        "highter_name",
        "central_name",
        "property_name",
        "sub_property_name",
        "security_level",
    ]:
        order_by = [{sort_by: sort_order}]
    else:
        order_by = [{"authority": {sort_by: sort_order}}]

    if keyword:
        search_query.update(
            {
                "_or": [
                    {"authority": {"authority_name": {"_ilike": f"%{keyword}%"}}},
                    {"authority": {"property_name": {"_ilike": f"%{keyword}%"}}},
                    {"authority": {"sub_property_name": {"_ilike": f"%{keyword}%"}}},
                ]
            }
        )

    # 2. 取得使用者身份
    user = await check_user_perm(["pre-audit-notification-all-all"], credentials)

    if user.is_admin:
        # 全都撈，原本的路
        result = await get_pre_audit_notification_audit_sessions_admin_page_service(
            search_query=search_query,
            limit=limit,
            offset=offset,
            order_by=order_by,
            email=user.email,
        )
    elif user.type == "otp":
        # 只撈 audit_session 有 next_committee的場次
        next_committee_id = user.id
        search_query.update(
            {
                "audit_session_next_committees": {
                    "next_committee": {"id": {"_eq": next_committee_id}},
                    "is_selected": {"_eq": True},
                    "is_deleted": {"_eq": False},
                    "type": {"_eq": "committee"},
                }
            }
        )
        result = await get_pre_audit_notification_audit_sessions_otp_page_service(
            search_query=search_query,
            limit=limit,
            offset=offset,
            order_by=order_by,
            next_committee_id=str(next_committee_id),
        )
    else:  # SSO 及 帳號非admin登入
        # audit_session 撈對應的 next_committee or next_observer，有資料的欄位 role填入對應的直， observer or observation
        email = user.email
        search_query.update(
            {
                "_or": [
                    {
                        "audit_session_next_committees": {
                            "next_committee": {"email": {"_eq": email}},
                            "is_selected": {"_eq": True},
                            "is_deleted": {"_eq": False},
                            "type": {"_eq": "visitor"},
                        }
                    },
                    {
                        "audit_session_next_observers": {
                            "next_observer": {"email": {"_eq": email}},
                            "is_selected": {"_eq": True},
                            "is_deleted": {"_eq": False},
                        }
                    },
                ]
            }
        )
        result = await get_pre_audit_notification_audit_sessions_sso_page_service(
            search_query=search_query,
            limit=limit,
            offset=offset,
            order_by=order_by,
            email=email,
        )

    count = result.get("count")
    audit_sessions = result.get("audit_sessions")

    return {
        "page": offset,
        "page_total": math.ceil(count["aggregate"]["count"] / limit),
        "audit_sessions": audit_sessions,
    }


async def get_pre_notification_recipients_service(
    audit_session_id: UUID,
    recipient_type: str,
) -> PreNotificationRecipientsData:
    """
    列出稽核行前通知的收件者
    Args:
        audit_session_id (str): 稽核場次ID。
        type (str): 收件者類型，"committee" 或 "observer" or "observation"。
    Returns:
        dict: 包含收件者資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        if recipient_type not in [
            "committee",
            "observer",
            "observation",
            "other_worker",
        ]:
            raise ValueError("Invalid recipient type")

        data = {}
        # 1. 根據 type 查詢相應的收件者
        if recipient_type == "committee":
            data = await get_committees_by_session_id_and_type(
                audit_session_id=audit_session_id, committee_type="committee"
            )
        elif recipient_type == "observer":
            data = await get_observers_by_session_id(audit_session_id)
        elif recipient_type == "observation":
            data = await get_committees_by_session_id_and_type(
                audit_session_id=audit_session_id, committee_type="visitor"
            )
        elif recipient_type == "other_worker":
            data = await get_other_workers_by_session_id(audit_session_id)

        return data
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"Error listing pre-audit notification recipients: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"Error listing pre-audit notification recipients: {str(e)}"
            logger.error(error_text)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_text,
        )


async def get_other_workers_by_session_id(
    audit_session_id: UUID,
) -> PreNotificationRecipientsData:
    """
    列出其他工作人員
    Args:
        audit_session_id (UUID): 稽核場次ID。
    Returns:
        dict: 包含觀察員資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_other_workers_by_session_id.gql",
                {"audit_session_id": str(audit_session_id)},
            )

        audit_sessions = resp.get("audit_sessions", [])

        result = {}

        for session in audit_sessions:
            authority = session.get("authority", {})
            result.update({"authority_name": authority.get("authority_name", "")})

            audit_session_other_workers = session.get("audit_session_other_workers", [])
            result["recipients"] = [
                {
                    "audit_session_next_id": audit_session_id,  # 不重要
                    "next_id": audit_session_other_worker.get(
                        "id"
                    ),  # 方便前端，其他工作人員也帶 next_id 下來
                    "name": audit_session_other_worker.get("name", ""),
                    "email": audit_session_other_worker.get("email", ""),
                }
                for audit_session_other_worker in audit_session_other_workers
            ]

        return result
    except Exception as e:
        logger.error(f"Error listing audit_session_other_workers by session ID: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to list audit_session_other_workers by session ID",
        )


async def get_observers_by_session_id(
    audit_session_id: UUID,
) -> PreNotificationRecipientsData:
    """
    列出觀察員
    Args:
        audit_session_id (UUID): 稽核場次ID。
    Returns:
        dict: 包含觀察員資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_observers_by_session_id.gql",
                {"audit_session_id": str(audit_session_id)},
            )

        audit_sessions = resp.get("audit_sessions", [])

        result = {}

        for session in audit_sessions:
            authority = session.get("authority", {})
            result.update({"authority_name": authority.get("authority_name", "")})

            observers = session.get("audit_session_next_observers", [])
            result["recipients"] = [
                {
                    "audit_session_next_id": observer.get("id"),
                    "next_id": observer.get("next_observer").get("id"),
                    "name": observer.get("next_observer").get("name", ""),
                    "email": observer.get("next_observer").get("email", ""),
                }
                for observer in observers
            ]

        return result
    except Exception as e:
        logger.error(f"Error listing observers by session ID: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to list observers by session ID",
        )


async def get_observations_by_session_id(
    audit_session_id: UUID,
) -> PreNotificationRecipientsData:
    """
    列出觀摩人員
    Args:
        audit_session_id (UUID): 稽核場次ID。
    Returns:
        dict: 包含觀摩人員資料。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_observations_by_session_id.gql",
                {"audit_session_id": str(audit_session_id)},
            )

        audit_sessions = resp.get("audit_sessions", [])

        result = {}

        for session in audit_sessions:
            authority = session.get("authority", {})
            result.update({"authority_name": authority.get("authority_name", "")})

            observations = session.get("audit_session_next_observations", [])
            result["recipients"] = [
                {
                    "audit_session_next_id": observation.get("id"),
                    "next_id": observation.get("next_observation").get("id"),
                    "name": observation.get("next_observation").get("name", ""),
                    "email": observation.get("next_observation").get("email", ""),
                }
                for observation in observations
            ]

        return result
    except Exception as e:
        logger.error(f"Error listing observations by session ID: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to list observations by session ID",
        )


async def get_committees_by_session_id_and_type(
    audit_session_id: UUID,
    committee_type: str,
) -> PreNotificationRecipientsData:
    """
    列出觀察員
    Args:
        audit_session_id (UUID): 稽核場次ID。
    Returns:
        dict: 包含通知稽核委員頁面的資料結構。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_committees_by_session_id.gql",
                {"audit_session_id": str(audit_session_id), "type": committee_type},
            )

        audit_sessions = resp.get("audit_sessions", [])

        result = {}

        for session in audit_sessions:
            authority = session.get("authority", {})
            result.update({"authority_name": authority.get("authority_name", "")})

            committees = session.get("audit_session_next_committees", [])
            result["recipients"] = [
                {
                    "audit_session_next_id": committee.get("id"),
                    "next_id": committee.get("next_committee").get("id"),
                    "name": committee.get("next_committee").get("name", ""),
                    "email": committee.get("next_committee").get("email", ""),
                }
                for committee in committees
            ]

        return result
    except Exception as e:
        logger.error(f"Error listing committees by session ID: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to list committees by session ID",
        )


async def get_pre_audit_notification_filling_service(
    audit_session_id: UUID,
    page_type: PreNotificationPageType,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    queried_user_id: UUID | None = None,
) -> PreNotificationUserFillingData:
    """
    獲取稽核行前通知填寫頁面資料
    Args:
        audit_session_id (UUID): 稽核場次ID。
        page_type (PreNotificationPageType): 進入的頁面類型，可能是 "committee", "observer" 或 "observation"。
        credentials
    Returns:
        dict: 包含填寫頁面資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    user = await check_user_perm(["pre-audit-notification-all-all"], credentials)
    queried_users = await get_effective_user_list(user, audit_session_id, page_type)
    if not queried_users:
        return {
            "queried_users": [],
            "queried_user": {},
            "audit_session_document": {"it_checklist": [], "ot_checklist": []},
        }
    if not queried_user_id:
        queried_user_id = queried_users[0].get("id")
    queried_user = await get_effective_user(
        audit_session_id, queried_user_id, page_type
    )
    user_fill_status_dict = (
        await get_editor_pre_notification_fill_status_by_audit_session_id(
            audit_session_id, page_type
        )
    )
    queried_users = [
        {**item, "fill_status": user_fill_status_dict.get(item["id"], False)}
        for item in queried_users
    ]
    try:
        data = {}
        # 1. 根據 查詢相應的填寫頁面資料
        if page_type == "committee":
            data = await get_committee_filling_data(audit_session_id, queried_user_id)
        elif page_type == "observer":
            data = await get_observer_filling_data(audit_session_id, queried_user_id)
        elif page_type == "observation":
            data = await get_observation_filling_data(audit_session_id, queried_user_id)
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_SUCC,
        )
        data["queried_user"] = queried_user
        data["queried_users"] = queried_users
        return data
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except Exception as e:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_FAIL,
        )
        role = "管理者"
        if page_type == "committee":
            role = "稽核委員"
        elif page_type == "observer":
            role = "觀察員"
        elif page_type == "observation":
            role = "觀摩人員"
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"取得{role}{queried_user_id}資料時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"取得{role}{queried_user_id}資料時發生錯誤: {str(e)}"
            logger.error(error_text)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_text,
        )


async def get_all_filling_data(
    audit_session_id: UUID,
    page_type: PreNotificationPageType,
    queried_user_id: UUID | None = None,
) -> PreNotificationUserFillingData:
    """
    獲取稽核委員填寫頁面資料
    Args:
        audit_session_id (UUID): 稽核場次ID。
        queried_user_id (UUID): committee, observer id
        page_type (PreNotificationPageType): 進入的頁面類型，可能是 "committee", "observer" 或 "observation"。
    Returns:
        dict: 包含所有填寫頁面資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        if page_type == "committee":
            result = await get_committee_filling_data(audit_session_id, queried_user_id)
        elif page_type == "observer":
            result = await get_observer_filling_data(audit_session_id, queried_user_id)
        else:  # page_type == "observation"
            result = await get_observation_filling_data(
                audit_session_id, queried_user_id
            )
        return result
    except Exception as e:
        role = "稽核委員"
        if page_type == "observer":
            role = "觀察員"
        elif page_type == "observation":
            role = "觀摩人員"
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得{role}{queried_user_id}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得{role}{queried_user_id}資料時發生錯誤: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get all filling data: {error_text}",
        )


async def get_committee_filling_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> PreNotificationUserFillingData:
    """
    獲取稽核委員填寫頁面資料
    Args:
        audit_session_id (UUID): 稽核場次ID。
        user_id (UUID): 使用者ID，這裡是 committee_id。
    Returns:
        dict: 包含稽核委員填寫頁面資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        audit_session_documents = {}
        authority_type_resp = await get_audit_session_authority_type(audit_session_id)
        # 機關類型 ex. 公務機關及特定非公務機關
        authority_type = authority_type_resp.get("authority_type")
        # 獲取該稽核場次 是否工控
        authority_is_industry = authority_type_resp.get("authority_is_industry")
        committee_dimension_resp = await get_committee_dimension(user_id)
        committee_dimension_name = committee_dimension_resp.get("dimension_name")
        committee_dimension_id = committee_dimension_resp.get("dimension_id")
        async with get_gql_client() as c:
            authority_dimension_id_resp = await c.execute(
                "app/pre_audit_notification/gql/get_dimension_by_name_by_code.gql",
                {"name": authority_type, "code": "checklist_category"},
            )
        authority_type_dimension_id = authority_dimension_id_resp.get("phrases")[0].get(
            "id"
        )

        # 當委員為工控時需要多撈ot表
        if authority_is_industry and committee_dimension_name in ["工業控制"]:
            async with get_gql_client() as c:
                industry_dimension_id_resp = await c.execute(
                    "app/pre_audit_notification/gql/get_dimension_by_name_by_code.gql",
                    {"name": "工控", "code": "checklist_category"},
                )

            industry_dimension_id = industry_dimension_id_resp.get("phrases")[0].get(
                "id"
            )
            ot_checklist_document_id = await get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type(
                audit_session_id, industry_dimension_id, "checklist_management"
            )
            async with get_gql_client() as c:
                resp = await c.execute(
                    "app/pre_audit_notification/gql/get_pre_audit_fills_by_audit_session_id_user_id.gql",
                    {
                        "audit_session_id": audit_session_id,
                        "audit_session_document_id": ot_checklist_document_id,
                        "user_id": user_id,
                        "checklist_item_dimension_id": committee_dimension_id,
                    },
                )
            ot_checklist = resp.get("audit_session_documents")
            if not ot_checklist:
                raise HTTPException(
                    status_code=404,
                    detail="工業控制系統或運營科技資安稽核實地稽核紀錄表不存在",
                )
            audit_session_documents["ot_checklist"] = ot_checklist
        # 所有委員都要撈IT表
        it_checklist_document_id = await get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type(
            audit_session_id, authority_type_dimension_id, "checklist_management"
        )
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_pre_audit_fills_by_audit_session_id_user_id.gql",
                {
                    "audit_session_id": audit_session_id,
                    "audit_session_document_id": it_checklist_document_id,
                    "user_id": user_id,
                    "checklist_item_dimension_id": committee_dimension_id,
                },
            )
        it_checklist = resp.get("audit_session_documents")
        if not it_checklist:
            raise HTTPException(
                status_code=404,
                detail="資通安全稽核實地稽核表不存在",
            )
        audit_session_documents["it_checklist"] = it_checklist
        return {"audit_session_document": audit_session_documents}
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得稽核委員{user_id}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得稽核委員{user_id}資料時發生錯誤: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get committee filling data: {error_text}",
        )


async def get_observer_filling_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> PreNotificationUserFillingData:
    """
    獲取觀察員填寫頁面資料
    Args:
        audit_session_id (UUID): 稽核場次ID。
        user_id (UUID): 使用者ID，這裡是 observer_id。
    Returns:
        dict: 包含觀察員填寫頁面資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        # 所有委員都要撈IT表
        audit_session_documents = {}
        # 獲取該稽核場次
        authority_type_resp = await get_audit_session_authority_type(audit_session_id)
        # 機關類型 ex. 公務機關及特定非公務機關
        authority_type = authority_type_resp.get("authority_type")
        observer_dimension_resp = await get_observer_dimension(user_id)
        observer_dimension_id = observer_dimension_resp.get("dimension_id")
        async with get_gql_client() as c:
            authority_dimension_id_resp = await c.execute(
                "app/pre_audit_notification/gql/get_dimension_by_name_by_code.gql",
                {"name": authority_type, "code": "checklist_category"},
            )
        authority_type_dimension_id = authority_dimension_id_resp.get("phrases")[0].get(
            "id"
        )
        it_checklist_document_id = await get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type(
            audit_session_id, authority_type_dimension_id, "checklist_management"
        )
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_pre_audit_fills_by_audit_session_id_user_id.gql",
                {
                    "audit_session_id": audit_session_id,
                    "audit_session_document_id": it_checklist_document_id,
                    "user_id": user_id,
                    "checklist_item_dimension_id": observer_dimension_id,
                },
            )
        it_checklist = resp.get("audit_session_documents")
        if not it_checklist:
            raise HTTPException(
                status_code=404,
                detail="資通安全稽核實地稽核表不存在",
            )
        audit_session_documents["it_checklist"] = it_checklist
        return {"audit_session_document": audit_session_documents}
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得觀察員{user_id}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得觀察員{user_id}資料時發生錯誤: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get observer filling data: {error_text}",
        )


async def get_observation_filling_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> PreNotificationUserFillingData:
    """
    獲取觀摩人員填寫頁面資料
    Args:
        audit_session_id (UUID): 稽核場次ID。
        user_id (UUID): 使用者ID，這裡是 bservation_id。
    Returns:
        dict: 包含觀摩人員填寫頁面資料的字典。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        # 所有委員都要撈IT表
        audit_session_documents = {}
        # 獲取該稽核場次
        authority_type_resp = await get_audit_session_authority_type(audit_session_id)
        # 機關類型 ex. 公務機關及特定非公務機關
        authority_type = authority_type_resp.get("authority_type")
        observation_dimension_resp = await get_observation_dimension(user_id)
        observation_dimension_id = observation_dimension_resp.get("dimension_id")
        async with get_gql_client() as c:
            authority_dimension_id_resp = await c.execute(
                "app/pre_audit_notification/gql/get_dimension_by_name_by_code.gql",
                {"name": authority_type, "code": "checklist_category"},
            )
        authority_type_dimension_id = authority_dimension_id_resp.get("phrases")[0].get(
            "id"
        )
        it_checklist_document_id = await get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type(
            audit_session_id, authority_type_dimension_id, "checklist_management"
        )
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/pre_audit_notification/gql/get_pre_audit_fills_by_audit_session_id_user_id.gql",
                {
                    "audit_session_id": audit_session_id,
                    "audit_session_document_id": it_checklist_document_id,
                    "user_id": user_id,
                    "checklist_item_dimension_id": observation_dimension_id,
                },
            )
        it_checklist = resp.get("audit_session_documents")
        if not it_checklist:
            raise HTTPException(
                status_code=404,
                detail="資通安全稽核實地稽核表不存在",
            )
        audit_session_documents["it_checklist"] = it_checklist
        return {"audit_session_document": audit_session_documents}
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得觀摩人員{user_id}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得觀摩人員{user_id}資料時發生錯誤: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get observation filling data: {error_text}",
        )


async def generate_checklists_query_string() -> str:
    """
    程式碼產出query checklist gql
    """
    checklist_entry_fields = [
        "id",
        "checklist_result",
        "checklist_reason",
        "checklist_record",
        "editor_type",
        "editor_id",
    ]

    checklist_item_fields = [
        "id",
        "content",
        {
            "checklist_entries": {
                "where": {"is_deleted": {"_eq": False}},
                "fields": checklist_entry_fields,
            }
        },
    ]

    checklist_topic_fields = [
        "id",
        "title",
        "order",
        {
            "checklist_items": {
                "where": {"is_deleted": {"_eq": False}},
                "order_by": {"order": "asc"},
                "fields": checklist_item_fields,
            }
        },
    ]

    fields = [
        "id",
        "name",
        {
            "checklist_topics": {
                "where": {"is_deleted": {"_eq": False}},
                "order_by": {"order": "asc"},
                "fields": checklist_topic_fields,
            }
        },
    ]

    return generate_get_query(table="checklist", fields=fields)


async def get_checklist_items_service(
    id: UUID,
) -> list[dict]:
    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_checklists_query_string()

    async with get_flexible_gql_client() as client:
        checklist_items_resp = await client.execute(query_str, {"where": variables})

    return checklist_items_resp.get("checklist")


async def generate_checklist_entry_query_string() -> str:
    """
    程式碼產出query checklist_entry gql
    """
    query_str = generate_get_query(
        table="checklist_entry",
        fields=[
            "id",
            "audit_session_document_id",
            "checklist_item_id",
            "checklist_result",
            "checklist_reason",
            "created_at",
            "updated_at",
            "is_deleted",
            "deleted_at",
            "editor_type",
            "editor_id",
            "checklist_record",
        ],
    )
    return query_str


async def get_checklist_entry_items_service(
    audit_session_document_id: UUID,
    user_id: UUID,
) -> list[dict]:
    variables = {
        "audit_session_document_id": {"_eq": f"{audit_session_document_id}"},
        "editor_id": {"_eq": f"{user_id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_checklist_entry_query_string()

    async with get_flexible_gql_client() as client:
        checklist_entry_items_resp = await client.execute(
            query_str, {"where": variables}
        )

    return checklist_entry_items_resp.get("checklist_entry")
