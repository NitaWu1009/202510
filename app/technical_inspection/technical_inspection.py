"""
technical inspection Module
"""

import logging
import math
from uuid import UUID

from app.helper.graphql.client import get_gql_client
from app.utils.audit_session_service import get_audit_session_year

from .schema import (
    AuditSessionsDataResponse,
    TechnicalInspectionDataResponse,
    TechnicalInspectionListResponse,
)

logger = logging.getLogger(__name__)


async def get_audit_sessions_technical_inspection_page_service(
    limit: int,
    offset: int,
    sort_order: str = "desc",
    sort_by: str = "on_site_audit_date",
    authority_name: str | None = None,
    higher_name: str | None = None,
    central_name: str | None = None,
    keyword: str | None = None,
) -> AuditSessionsDataResponse:
    """
    列出符合條件可以技術檢測的稽核場次
    Args:

    Returns:
        dict: {
            "audit_sessions": 稽核場次相關資料
        }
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

    # 1. 列出所有符合的稽核場次
    async with get_gql_client() as c:
        audit_session_list_resp = await c.execute(
            "app/technical_inspection/gql/get_all_audit_session_technical_inspection.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
            },
        )

    audit_sessions = audit_session_list_resp.get("audit_sessions", [])
    count = audit_session_list_resp.get("audit_sessions_aggregate")
    return {
        "page": offset,
        "page_total": math.ceil(count["aggregate"]["count"] / limit),
        "audit_sessions": audit_sessions,
    }


async def get_technical_inspection_page_service(
    audit_session_id: UUID,
) -> TechnicalInspectionDataResponse:
    """
    獲取相對應的技術檢測表
    Args:
        audit_session_id (UUID): 稽核場次ID。
    Returns:
        dict: {
            "audit_session_id": 稽核場次ID。
            "technical_inspection_category":技術檢測項目資料。
        }
    """
    resp_data = {"audit_session_id": str(audit_session_id)}
    audit_session_year_resp = await get_audit_session_year(audit_session_id)
    year = audit_session_year_resp.get("year")
    # 1. 拿取該稽核場次的技術檢測填寫資料
    async with get_gql_client() as c:
        technical_inspection_detail_resp = await c.execute(
            "app/technical_inspection/gql/get_technical_inspection_by_audit_session_id.gql",
            {"audit_session_id": str(audit_session_id), "year": year},
        )
    resp_data["technical_inspection_category"] = technical_inspection_detail_resp.get(
        "technical_inspection_category"
    )

    return resp_data


async def upsert_technical_inspection_page_data_service(
    audit_session_id: UUID,
    is_completed: bool,
    technical_inspection_entries: list,
    technical_inspection_item_scores: list,
) -> TechnicalInspectionListResponse:
    """當用戶填寫完技術檢測發現，點選儲存草稿或送出後，更新資料庫資料。
    Args:
        audit_session_id (UUID): 稽核場次ID。
        is_completed (bool): 是否已完成填寫技術檢測發現。
        technical_inspection_entries (list): 用戶填寫的技術檢測發現列表。
        technical_inspection_item_scores (list): 用戶填寫的技術檢測小項評分。
    Returns:
        dict:{
            "is_completed": 是否已完成填寫技術檢測發現。
            "audit_session_id": 稽核場次ID。
            "technical_inspection_entries": 是否有更新用戶填寫的技術檢測發現列表。
            "technical_inspection_item_scores": 是否有更新用戶填寫的技術檢測小項評分。
        }
    """
    resp_data = {"audit_session_id": audit_session_id}
    # 1. 更新建立技術檢測發現列表資料
    update_technical_inspection_status = False
    if technical_inspection_entries:
        async with get_gql_client() as c:
            technical_inspection_entries_resp = await c.execute(
                "app/technical_inspection/gql/upsert_technical_inspection_entries.gql",
                {"objects": technical_inspection_entries},
            )
        update_technical_inspection_status = (
            technical_inspection_entries_resp
            and "insert_technical_inspection_entry" in technical_inspection_entries_resp
            and technical_inspection_entries_resp["insert_technical_inspection_entry"][
                "affected_rows"
            ]
            > 0
        )

    resp_data["technical_inspection_entries"] = update_technical_inspection_status

    # 2. 更新建立技術檢測發現評分資料
    update_technical_inspection_item_score_status = False
    if technical_inspection_item_scores:
        async with get_gql_client() as c:
            technical_inspection_item_score_resp = await c.execute(
                "app/technical_inspection/gql/upsert_technical_inspection_item_scores.gql",
                {"objects": technical_inspection_item_scores},
            )
        update_technical_inspection_item_score_status = (
            technical_inspection_item_score_resp
            and "insert_technical_inspection_item_score"
            in technical_inspection_item_score_resp
            and technical_inspection_item_score_resp[
                "insert_technical_inspection_item_score"
            ]["affected_rows"]
            > 0
        )
    resp_data["technical_inspection_item_scores"] = (
        update_technical_inspection_item_score_status
    )
    resp_data["is_completed"] = False
    if is_completed:
        # 3. 更新該稽核場次的技術檢測發現已完成填寫狀態
        async with get_gql_client() as c:
            update_technical_inspection_status_resp = await c.execute(
                "app/technical_inspection/gql/update_audit_session_technical_inspection_status_by_id.gql",
                {"id": audit_session_id},
            )
        resp_data["is_completed"] = is_completed
    return resp_data
