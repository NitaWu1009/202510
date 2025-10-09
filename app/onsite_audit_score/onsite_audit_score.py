"""
Onsite audit Score Module
"""

import logging
import math
from datetime import datetime
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.audit_report_generator.service.audit_report_generator_service import (
    count_same_dimension_audit_report_generator_byaudit_session_id_by_dimension_id,
    upsert_audit_report_generator_service,
)
from app.helper.graphql.client import get_flexible_gql_client, get_gql_client
from app.model.ai_service import get_ai_answer_service
from app.oidc.auth import check_user_perm
from app.utils.audit_session_service import (
    get_audit_session_authority_type,
    get_audit_session_is_selected_user_count,
    get_audit_session_observers,
    get_audit_session_year,
)
from app.utils.auto_generate_gql_service import generate_get_query
from app.utils.document_service import (
    get_checklist_document_id_by_type,
    get_checklist_topic_dimension_by_checklist_item_id,
    get_onsite_audit_score_document_id_by_type,
)
from app.utils.user_service import (
    get_committee_dimension,
    get_committee_name_by_next_committee_id,
    get_effective_user,
    get_effective_user_list,
    get_observation_dimension,
    get_observer_dimension,
)

from .schema import (
    AuditSessionsData,
    FeedbackForm,
    GetOnsiteAuditScoreDataResponse,
    GetOnsiteAuditScoreFeedbackData,
    OnsiteAuditScoreAdminResponse,
    OnsiteAuditScoreCommitteeListResponse,
    OnsiteAuditScoreCommitteeResponse,
    OnsiteAuditScoreFillStatusCount,
    OnsiteAuditScoreObserverAndObservationListResponse,
    OnsiteAuditScoreObserverAndObservationResponse,
    OnsiteAuditScorePageType,
    UpdateOnsiteAuditScoreDataResponse,
)

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def get_onsite_audit_score_page_service(
    audit_session_id: UUID,
    page_type: OnsiteAuditScorePageType,
    queried_user_id: UUID | None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetOnsiteAuditScoreDataResponse:
    """當用戶進入稽核發現及評分，點選填寫後，依照用戶權限拿取稽核發現及評分相關資料。
    Args:
        audit_session_id (UUID): 受稽稽核機場次ID。
        user_id (UUID): 用戶ID。
        queried_user_id(UUID): 撈取的用戶填寫ID。
        page_type (OnsiteAuditScorePageType): 用戶填寫頁面，可能為 "committee"、"observer"及"observation"。
    Returns:
        dict:{
            onsite_audit_score: 列出該用戶對該稽核場次的稽核評分表資料,
            onsite_audit_document: 列出該用戶對稽核發現的填寫資料,
            observer_score: 列出該用戶對該觀察員的評分資料,
            technical_inspection: 當稽核場次為技檢及用戶為非工業控治的稽核委員，才會有這選項。
            queried_users(list[dict]): 當用戶角色為admin，回傳該場次page_type的用戶列表。
            queried_user_id(UUID): 撈取的用戶填寫ID。
            註:page_type是committee才會去撈評分觀察員的資料(撈該場次的觀察員哪位還未評分)。
        }
    """

    perm_code = [
        "onsite-audit-score-all-all",
        "observer-audit-document-fill-all-all",
        "observation-audit-document-fill-all-all",
    ]
    user = await check_user_perm(perm_code, credentials)
    queried_users = await get_effective_user_list(user, audit_session_id, page_type)
    if not queried_users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to query users for audit session {audit_session_id} and page type {page_type}",
        )
    if not queried_user_id:
        queried_user_id = queried_users[0].get("id")
    queried_user = await get_effective_user(
        audit_session_id, queried_user_id, page_type
    )
    user_fill_status_dict = await get_user_fill_status(audit_session_id, page_type)
    queried_users = [
        {
            **item,
            "fill_status": user_fill_status_dict.get(item["id"], {}).get(
                "fill_status", False
            ),
        }
        for item in queried_users
    ]
    if page_type == "committee":
        await check_user_perm(["onsite-audit-score-all-all"], credentials)
        resp_data = await get_committee_onsite_audit_score_data(
            audit_session_id, queried_user_id
        )
    elif page_type == "observer":
        await check_user_perm(["observer-audit-document-fill-all-all"], credentials)
        resp_data = await get_observer_onsite_audit_score_data(
            audit_session_id, queried_user_id
        )
    elif page_type == "observation":
        await check_user_perm(["observation-audit-document-fill-all-all"], credentials)
        resp_data = await get_observation_onsite_audit_score_data(
            audit_session_id, queried_user_id
        )
    resp_data["is_completed"] = user_fill_status_dict.get(queried_user_id, {}).get(
        "fill_status", False
    )
    resp_data["queried_user_id"] = queried_user_id
    resp_data["queried_user"] = queried_user
    resp_data["queried_users"] = queried_users

    return resp_data


async def get_all_onsite_audit_score_data(
    audit_session_id: UUID,
    page_type: str,
) -> OnsiteAuditScoreAdminResponse:
    """
    當稽核發現評分表，撈相對應得稽核場次類型 工控及一般(策略、管理、技術)，撈評分表項目式會依照用戶的構面撈出相對應的選項。
    當稽核場次為工控且委員構面為工業控制時，需要撈工控的稽核發現表。
    若稽核場次為技檢且委員構面不是工業控制時，需要撈技術檢測發現表。
    """
    resp_data = {"audit_session_id": str(audit_session_id)}
    audit_session_year_resp = await get_audit_session_year(audit_session_id)
    year = audit_session_year_resp.get("year")
    authority_type_resp = await get_audit_session_authority_type(audit_session_id)
    authority_is_industry = authority_type_resp.get("authority_is_industry")
    authority_is_tech = authority_type_resp.get("authority_is_tech")

    # 1. 依照場次類型拿取對應的稽核評分表資料。ex: 工控及一般(策略、管理、技術)
    onsite_audit_score = await get_onsite_audit_score_document_id_by_type(
        type=("工控" if authority_is_industry else "策略、管理、技術"),
        year=year,
    )
    onsite_audit_document_id = onsite_audit_score.get("document_id")
    async with get_gql_client() as c:
        onsiteAuditScore_resp = await c.execute(
            "app/onsite_audit_score/gql/get_all_onsite_audit_score_entries_by_onsite_audit_score.gql",
            {
                "onsite_audit_score_id": str(onsite_audit_document_id),
                "audit_session_id": str(audit_session_id),
                "member_type": page_type,
            },
        )
    resp_data["onsite_audit_score"] = onsiteAuditScore_resp.get(
        "onsite_audit_score_sheet", []
    )

    # 2. 依照場次類型拿取對應的稽核評分表資料
    async with get_gql_client() as c:
        onsite_audit_document_resp = await c.execute(
            "app/onsite_audit_score/gql/get_all_onsite_audit_checklist_by_audit_session_id_by_onsite_audit_document_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "editor_type": page_type,
            },
        )
    resp_data["onsite_audit_document"] = onsite_audit_document_resp.get(
        "audit_session_documents", []
    )
    # 3. 依照非工控委員及稽核場次為技檢時，需撈取的技術檢測發現表資料
    if authority_is_tech:
        # 拿取該稽核場次的技術檢測填寫資料
        async with get_gql_client() as c:
            technical_inspection_detail_resp = await c.execute(
                "app/onsite_audit_score/gql/get_all_technical_inspection_by_audit_session_id.gql",
                {
                    "audit_session_id": str(audit_session_id),
                    "editor_type": page_type,
                    "year": year,
                },
            )
        resp_data["technical_inspection"] = technical_inspection_detail_resp.get(
            "technical_inspection_category"
        )

    # 4. 拿取已填寫觀察員評分表資料
    async with get_gql_client() as c:
        observer_score_resp = await c.execute(
            "app/onsite_audit_score/gql/get_all_observer_score_by_audit_session_id.gql",
            {"audit_session_id": str(audit_session_id)},
        )

    observer_score_items = observer_score_resp.get("observer_score", [])
    observer_score_map = {item["id"] for item in observer_score_items}
    audit_session_next_observers = await get_audit_session_observers(audit_session_id)

    # 列出所有未被觀察員評分表
    unscored_next_observer = [
        {"id": o["id"], "name": o["name"]}
        for o in audit_session_next_observers
        if o.get("id") not in observer_score_map
    ]
    resp_data["unscored_next_observers"] = unscored_next_observer

    observer_score_data = []
    observer_obj = {item["id"]: item for item in audit_session_next_observers}

    observer_score_data = [
        {
            "id": item.get("id"),
            "name": observer_obj.get(item.get("next_observer_id"), {}).get("name"),
            "score": item.get("score"),
            "next_committee_id": item.get("next_committee_id"),
            "observer_id": item.get("next_observer_id"),
        }
        for item in observer_score_items
    ]

    resp_data["observer_score"] = observer_score_data
    return resp_data


async def get_committee_onsite_audit_score_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> OnsiteAuditScoreCommitteeResponse:
    """
    當稽核發現評分表，撈相對應得稽核場次類型 工控及一般(策略、管理、技術)，撈評分表項目式會依照用戶的構面撈出相對應的選項。
    當稽核場次為工控且委員構面為工業控制時，需要撈工控的稽核發現表。
    若稽核場次為技檢且委員構面不是工業控制時，需要撈技術檢測發現表。
    """
    resp_data = {"audit_session_id": str(audit_session_id)}
    audit_session_year_resp = await get_audit_session_year(audit_session_id)
    year = audit_session_year_resp.get("year")
    authority_type_resp = await get_audit_session_authority_type(audit_session_id)
    authority_type = authority_type_resp.get("authority_type")
    authority_is_industry = authority_type_resp.get("authority_is_industry")
    authority_is_tech = authority_type_resp.get("authority_is_tech")
    committee_dimension_name_resp = await get_committee_dimension(user_id)
    committee_dimension_name = committee_dimension_name_resp.get("dimension_name")
    committee_dimension_id = committee_dimension_name_resp.get("dimension_id")
    # 1. 依照委員類型拿取對應的稽核評分表資料。ex: 工控及一般(策略、管理、技術)
    onsite_audit_score = await get_onsite_audit_score_document_id_by_type(
        type=(
            "工控"
            if committee_dimension_name in ["工業控制"] and authority_is_industry
            else "策略、管理、技術"
        ),
        year=year,
    )
    onsite_audit_document_id = onsite_audit_score.get("document_id")
    async with get_gql_client() as c:
        onsiteAuditScore_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_entries_by_onsite_audit_score_by_user_id.gql",
            {
                "onsite_audit_score_id": str(onsite_audit_document_id),
                "audit_session_id": str(audit_session_id),
                "user_id": str(user_id),
                "dimension_id": str(committee_dimension_id),
            },
        )
    resp_data["onsite_audit_score"] = onsiteAuditScore_resp.get(
        "onsite_audit_score_sheet", []
    )

    # 2. 依照委員類型拿取對應的稽核評分表資料
    checklist = await get_checklist_document_id_by_type(
        type=(
            "工控"
            if committee_dimension_name in ["工業控制"] and authority_is_industry
            else authority_type
        ),
        year=year,
    )
    checklist_id = checklist.get("document_id")
    async with get_gql_client() as c:
        onsite_audit_document_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_checklist_by_audit_session_id_by_onsite_audit_document_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "onsite_audit_document_id": str(checklist_id),
                "user_id": str(user_id),
                "checklist_item_dimension_id": str(committee_dimension_id),
            },
        )
    resp_data["onsite_audit_document"] = onsite_audit_document_resp.get(
        "audit_session_documents", []
    )
    # 3. 依照非工控委員及稽核場次為技檢時，需撈取的技術檢測發現表資料
    if authority_is_tech and committee_dimension_name not in ["工業控制"]:
        # 拿取該稽核場次的技術檢測填寫資料
        async with get_gql_client() as c:
            technical_inspection_detail_resp = await c.execute(
                "app/onsite_audit_score/gql/get_technical_inspection_by_audit_session_id.gql",
                {
                    "audit_session_id": str(audit_session_id),
                    "user_id": user_id,
                    "year": year,
                },
            )
        resp_data["technical_inspection"] = technical_inspection_detail_resp.get(
            "technical_inspection_category"
        )

    # 4. 拿取已填寫觀察員評分表資料
    async with get_gql_client() as c:
        observer_score_resp = await c.execute(
            "app/onsite_audit_score/gql/get_all_observer_score_by_audit_session_id.gql",
            {"audit_session_id": str(audit_session_id)},
        )

    observer_score_items = observer_score_resp.get("observer_score", [])
    observer_score_map = {item["id"]: item for item in observer_score_items}
    next_committee_observer_score_map = {
        item["next_committee_id"]: item for item in observer_score_items
    }
    audit_session_next_observers = await get_audit_session_observers(audit_session_id)
    audit_session_next_observers_map = {
        item["id"]: item["name"] for item in audit_session_next_observers
    }
    # 列出所有未被觀察員評分表
    unscored_next_observer = [
        {"id": o["id"], "name": o["name"]}
        for o in audit_session_next_observers
        if o.get("id") not in observer_score_map
    ]
    resp_data["unscored_next_observers"] = unscored_next_observer
    observer_score_data = {}

    committee_data = next_committee_observer_score_map.get(str(user_id))
    if committee_data:
        observer_id = str(committee_data.get("next_observer_id"))
        observer_name = audit_session_next_observers_map.get(observer_id, {})

        observer_score_data = {
            "id": str(committee_data.get("id")),
            "name": observer_name,
            "score": committee_data.get("score"),
            "next_committee_id": str(user_id),
            "next_observer_id": observer_id,
        }

    resp_data["observer_score"] = [observer_score_data]
    return resp_data


async def get_observer_onsite_audit_score_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> OnsiteAuditScoreObserverAndObservationResponse:
    """
    撈一般(策略、管理、技術)稽核發現評分表，撈評分表項目式會依照用戶的構面撈出相對應的選項。
    撈一般的稽核發現表。
    """
    resp_data = {"audit_session_id": str(audit_session_id)}
    audit_session_year_resp = await get_audit_session_year(audit_session_id)
    year = audit_session_year_resp.get("year")
    authority_type_resp = await get_audit_session_authority_type(audit_session_id)
    authority_type = authority_type_resp.get("authority_type")
    observer_dimension_resp = await get_observer_dimension(user_id)
    observer_dimension_id = observer_dimension_resp.get("dimension_id")
    # 拿取IT稽核評分表資料
    onsite_audit_score = await get_onsite_audit_score_document_id_by_type(
        type="策略、管理、技術",
        year=year,
    )
    onsite_audit_document_id = onsite_audit_score.get("document_id")
    async with get_gql_client() as c:
        onsiteAuditScore_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_entries_by_onsite_audit_score_by_user_id_sso.gql",
            {
                "onsite_audit_score_id": onsite_audit_document_id,
                "audit_session_id": str(audit_session_id),
                "user_id": str(user_id),
                "dimension_id": str(observer_dimension_id),
            },
        )
    resp_data["onsite_audit_score"] = onsiteAuditScore_resp.get(
        "onsite_audit_score_sheet", []
    )

    # 拿取IT稽核查檢表資料
    checklist = await get_checklist_document_id_by_type(
        type=authority_type,
        year=year,
    )
    checklist_id = checklist.get("document_id")
    async with get_gql_client() as c:
        onsite_audit_document_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_checklist_by_audit_session_id_by_onsite_audit_document_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "onsite_audit_document_id": str(checklist_id),
                "user_id": str(user_id),
                "checklist_item_dimension_id": str(observer_dimension_id),
            },
        )
    resp_data["onsite_audit_document"] = onsite_audit_document_resp.get(
        "audit_session_documents", []
    )

    return resp_data


async def get_observation_onsite_audit_score_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> OnsiteAuditScoreObserverAndObservationResponse:
    """
    撈一般(策略、管理、技術)稽核發現評分表，撈評分表項目式會依照用戶的構面撈出相對應的選項。
    撈一般的稽核發現表。
    """
    resp_data = {"audit_session_id": str(audit_session_id)}
    audit_session_year_resp = await get_audit_session_year(audit_session_id)
    year = audit_session_year_resp.get("year")
    authority_type_resp = await get_audit_session_authority_type(audit_session_id)
    authority_type = authority_type_resp.get("authority_type")
    observation_dimension_resp = await get_observation_dimension(user_id)
    observation_dimension_id = observation_dimension_resp.get("dimension_id")
    # 拿取IT稽核評分表資料
    onsite_audit_score = await get_onsite_audit_score_document_id_by_type(
        type="策略、管理、技術",
        year=year,
    )
    onsite_audit_document_id = onsite_audit_score.get("document_id")
    async with get_gql_client() as c:
        onsiteAuditScore_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_entries_by_onsite_audit_score_by_user_id_sso.gql",
            {
                "onsite_audit_score_id": onsite_audit_document_id,
                "audit_session_id": str(audit_session_id),
                "user_id": str(user_id),
                "dimension_id": str(observation_dimension_id),
            },
        )
    resp_data["onsite_audit_score"] = onsiteAuditScore_resp.get(
        "onsite_audit_score_sheet", []
    )

    # 拿取IT稽核查檢表資料
    checklist = await get_checklist_document_id_by_type(
        type=authority_type,
        year=year,
    )
    checklist_id = checklist.get("document_id")
    async with get_gql_client() as c:
        onsite_audit_document_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_checklist_by_audit_session_id_by_onsite_audit_document_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "onsite_audit_document_id": str(checklist_id),
                "user_id": str(user_id),
                "checklist_item_dimension_id": str(observation_dimension_id),
            },
        )
    resp_data["onsite_audit_document"] = onsite_audit_document_resp.get(
        "audit_session_documents", []
    )

    return resp_data


async def upsert_onsite_audit_score_page_data_service(
    audit_session_id: UUID,
    is_completed: bool,
    onsite_audit_score_entries: list,
    onsite_audit_document_entries: list,
    page_type: str,
    observer_score: dict | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UpdateOnsiteAuditScoreDataResponse:
    resp_data = {}
    """當用戶進入稽核發現及評分，填寫完成後，依照用戶權限更新稽核發現及評分相關資料。
    Args:
        audit_session_id(UUID): 稽核場次ID。
        onsite_audit_score_entries (list): 用戶填寫的稽核評分表資料列表。
        onsite_audit_document_entries (list): 用戶填寫的稽核查檢表資料列表。
        observer_score (dict): 用戶填寫的觀察員評分資料。
    Returns:
        dict:{
            onsite_audit_score: 列出該用戶對該稽核場次的稽核評分表資料,
            onsite_audit_document: 列出該用戶對該稽核場次的稽核發現資料，例：技術檢測及實地稽核發現。
            observer_score: 列出該用戶對該觀察員的評分資料。
            註:type是committee才需要更新評分觀察員的資料
        }
    """
    audit_session_id = audit_session_id
    is_completed = is_completed
    onsite_audit_score_entries = onsite_audit_score_entries
    onsite_audit_document_entries = onsite_audit_document_entries
    observer_score = observer_score
    page_type = page_type
    perm_code = [
        "onsite-audit-score-all-all",
        "observer-audit-document-fill-all-all",
        "observation-audit-document-fill-all-all",
    ]
    user = await check_user_perm(perm_code, credentials)

    resp_data = {}
    if page_type == "committee":
        await check_user_perm(["onsite-audit-score-all-all"], credentials)
        resp_data = await upsert_committee_onsite_audit_score_data(
            onsite_audit_score_entries,
            onsite_audit_document_entries,
            observer_score,
        )
    elif page_type == "observer":
        await check_user_perm(["observer-audit-document-fill-all-all"], credentials)
        resp_data = await upsert_observer_onsite_audit_score_data(
            onsite_audit_score_entries, onsite_audit_document_entries
        )
    elif page_type == "observation":
        await check_user_perm(["observation-audit-document-fill-all-all"], credentials)
        resp_data = await upsert_observation_onsite_audit_score_data(
            onsite_audit_score_entries, onsite_audit_document_entries
        )
    if is_completed:
        # 建立稽核委員完成填寫狀態
        async with get_gql_client() as c:
            await c.execute(
                "app/onsite_audit_score/gql/create_onsite_audit_score_fill_status.gql",
                {
                    "object": {
                        "audit_session_id": audit_session_id,
                        "user_id": user.id,
                        "user_type": page_type,
                        "fill_status": True,
                    }
                },
            )

        # 檢查稽核場次是否所有委員都完成填寫
        # 稽核場次稽核委員人數
        audit_session_committee_count_resp = (
            await get_audit_session_is_selected_user_count(audit_session_id)
        )
        audit_session_committee_count = audit_session_committee_count_resp.get(
            "committee_users"
        )
        completed_committee_count_resp = await get_onsite_audit_score_fill_status_count(
            audit_session_id
        )
        audit_session_committee_count = completed_committee_count_resp.get(
            "completed_committee_count"
        )
        # 檢查稽核場次稽核委員人數是否與已填寫委員數量相同
        if audit_session_committee_count == audit_session_committee_count:
            # 更新audit_session.committees_review_opinion_fill_status為true
            async with get_gql_client() as c:
                await c.execute(
                    "app/onsite_audit_score/gql/update_audit_session_committees_review_opinion_fill_status_by_id.gql",
                    {
                        "id": audit_session_id,
                    },
                )
        onsite_audit_document_enties_by_user = (
            await get_onsite_audit_document_enties_service(audit_session_id, user.id)
        )
        for entry in onsite_audit_document_enties_by_user:
            # 查檢表
            onsite_audit_document_dimension = (
                await get_checklist_topic_dimension_by_checklist_item_id(
                    entry.get("document_item_id")
                )
            )
            dimension_id = onsite_audit_document_dimension.get("dimension_id")
            order_num = await count_same_dimension_audit_report_generator_byaudit_session_id_by_dimension_id(
                audit_session_id, dimension_id
            )
            committee_name = await get_committee_name_by_next_committee_id(
                entry.get("editor_id")
            )
            audit_report_generator_object = {
                "audit_session_id": entry.get("audit_session_id"),
                "phrase_name": onsite_audit_document_dimension.get("dimension_name"),
                "dimension_id": dimension_id,
                "name": committee_name,
                "next_committees_id": entry.get("editor_id"),
                "content_category": entry.get("content_category"),
                "content": entry.get("content"),
                "note": entry.get("note"),
                "audit_form_type": "onsite_audit",
                "audit_form_category": (
                    onsite_audit_document_dimension.get("dimension_name")
                    + "法遵符合情形"
                    if entry.get("content_category")
                    else "待改善事項"
                ),
                "order_num": order_num + 1,
            }
            await upsert_audit_report_generator_service([audit_report_generator_object])
    return resp_data


async def upsert_committee_onsite_audit_score_data(
    onsite_audit_score_entries: list,
    onsite_audit_document_entries: list,
    observer_score: dict,
) -> OnsiteAuditScoreCommitteeListResponse:
    resp_data = {}
    # 1. 更新建立稽核評分表資料
    update_onsite_audit_score_status = False
    if onsite_audit_score_entries:
        async with get_gql_client() as c:
            onsiteAuditScore_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_onsite_audit_score_entries.gql",
                {"objects": onsite_audit_score_entries},
            )
        update_onsite_audit_score_status = (
            onsiteAuditScore_resp
            and "insert_onsite_audit_score_entry" in onsiteAuditScore_resp
            and onsiteAuditScore_resp["insert_onsite_audit_score_entry"][
                "affected_rows"
            ]
            > 0
        )

    resp_data["onsite_audit_score"] = update_onsite_audit_score_status

    # 2. 更新稽核發現用戶填寫資料
    update_onsite_audit_document_status = False
    if onsite_audit_document_entries:
        async with get_gql_client() as c:
            onsite_audit_document_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_onsite_audit_document_entries.gql",
                {"objects": onsite_audit_document_entries},
            )
        update_onsite_audit_document_status = (
            onsite_audit_document_resp
            and "insert_onsite_audit_document_entry" in onsite_audit_document_resp
            and onsite_audit_document_resp["insert_onsite_audit_document_entry"][
                "affected_rows"
            ]
            > 0
        )
    resp_data["onsite_audit_document"] = update_onsite_audit_document_status

    # 3. 更新觀察員評分表資料
    update_observer_score_status = False
    if observer_score:
        async with get_gql_client() as c:
            observer_score_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_observer_scores.gql",
                {"objects": [observer_score]},
            )
        update_observer_score_status = (
            observer_score_resp
            and "insert_observer_score" in observer_score_resp
            and observer_score_resp["insert_observer_score"]["affected_rows"] > 0
        )
    resp_data["observer_score"] = update_observer_score_status

    return resp_data


async def upsert_observation_onsite_audit_score_data(
    onsite_audit_score_entries: list,
    onsite_audit_document_entries: list,
) -> OnsiteAuditScoreObserverAndObservationListResponse:
    resp_data = {}
    # 1. 更新建立稽核評分表資料
    update_onsite_audit_score_status = False
    if onsite_audit_score_entries:
        async with get_gql_client() as c:
            onsiteAuditScore_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_onsite_audit_score_entries.gql",
                {"objects": onsite_audit_score_entries},
            )
        update_onsite_audit_score_status = (
            onsiteAuditScore_resp
            and "insert_onsite_audit_score_entry" in onsiteAuditScore_resp
            and onsiteAuditScore_resp["insert_onsite_audit_score_entry"][
                "affected_rows"
            ]
            > 0
        )

    resp_data["onsite_audit_score"] = update_onsite_audit_score_status

    # 2. 更新稽核發現用戶填寫資料
    update_onsite_audit_document_status = False
    if onsite_audit_document_entries:
        async with get_gql_client() as c:
            onsite_audit_document_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_onsite_audit_document_entries.gql",
                {"objects": onsite_audit_document_entries},
            )
        update_onsite_audit_document_status = (
            onsite_audit_document_resp
            and "insert_onsite_audit_document_entry" in onsite_audit_document_resp
            and onsite_audit_document_resp["insert_onsite_audit_document_entry"][
                "affected_rows"
            ]
            > 0
        )
    resp_data["onsite_audit_document"] = update_onsite_audit_document_status

    return resp_data


async def upsert_observer_onsite_audit_score_data(
    onsite_audit_score_entries: list,
    onsite_audit_document_entries: list,
) -> OnsiteAuditScoreObserverAndObservationListResponse:
    resp_data = {}
    # 1. 更新建立稽核評分表資料
    update_onsite_audit_score_status = False
    if onsite_audit_score_entries:
        async with get_gql_client() as c:
            onsiteAuditScore_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_onsite_audit_score_entries.gql",
                {"objects": onsite_audit_score_entries},
            )
        update_onsite_audit_score_status = (
            onsiteAuditScore_resp
            and "insert_onsite_audit_score_entry" in onsiteAuditScore_resp
            and onsiteAuditScore_resp["insert_onsite_audit_score_entry"][
                "affected_rows"
            ]
            > 0
        )

    resp_data["onsite_audit_score"] = update_onsite_audit_score_status

    # 2. 更新稽核發現用戶填寫資料
    update_onsite_audit_document_status = False
    if onsite_audit_document_entries:
        async with get_gql_client() as c:
            onsite_audit_document_resp = await c.execute(
                "app/onsite_audit_score/gql/upsert_onsite_audit_document_entries.gql",
                {"objects": onsite_audit_document_entries},
            )
        update_onsite_audit_document_status = (
            onsite_audit_document_resp
            and "insert_onsite_audit_document_entry" in onsite_audit_document_resp
            and onsite_audit_document_resp["insert_onsite_audit_document_entry"][
                "affected_rows"
            ]
            > 0
        )
    resp_data["onsite_audit_document"] = update_onsite_audit_document_status

    return resp_data


async def get_onsite_audit_score_fill_status_count(
    audit_session_id: UUID,
) -> OnsiteAuditScoreFillStatusCount:
    async with get_gql_client() as c:
        completed_committee_count = 0
        onsite_audit_fill_status_resp = await c.execute(
            "app/onsite_audit_score/gql/get_committee_onsite_audit_fill_status_by_audit_session_id.gql",
            {"audit_session_id": audit_session_id},
        )
        onsite_audit_fill_status = onsite_audit_fill_status_resp.get(
            "onsite_audit_score_fill_status_aggregate"
        )
        if onsite_audit_fill_status:
            completed_committee_count = onsite_audit_fill_status.get("aggregate").get(
                "count"
            )
    return {"completed_committee_count": completed_committee_count}


async def generate_onsite_audit_document_entry_query_string() -> str:
    """
    程式碼產出query onsite_audit_document_entry gql
    """
    query_str = generate_get_query(
        table="onsite_audit_document_entry",
        fields=[
            "id",
            "audit_session_id",
            "editor_id",
            "editor_type",
            "content_category",
            "content",
            "note",
            "created_at",
            "updated_at",
            "deleted_at",
            "is_deleted",
            "document_item_id",
            "document_type",
        ],
    )

    return query_str


async def get_onsite_audit_document_enties_service(
    audit_session_id: UUID, user_id: UUID
) -> list[dict]:

    variables = {
        "audit_session_id": {"_eq": f"{audit_session_id}"},
        "document_type": {"_eq": "checklist_management"},
        "editor_type": {"_eq": "committee"},
        "editor_id": {"_eq": f"{user_id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_onsite_audit_document_entry_query_string()

    async with get_flexible_gql_client() as client:
        onsite_audit_document_entries_resp = await client.execute(
            query_str, {"where": variables}
        )

    return onsite_audit_document_entries_resp.get("onsite_audit_document_entry")


async def revise_onsite_audit_score_page_data_service(
    content: str,
) -> dict:
    """潤稿"""
    ai_response = await get_ai_answer_service(
        {
            "model": "cyber-comment-20250617",
            "messages": [{"role": "user", "content": content}],
        }
    )

    return ai_response


async def get_onsite_audit_score_audit_sessions_page_service(
    limit: int,
    offset: int,
    page_type: str,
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
    today = datetime.today().date()
    search_query.update({"on_site_audit_date": {"_lte": str(today)}})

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
    user = await check_user_perm(
        [
            "onsite-audit-score-all-all",
            "observer-audit-document-fill-all-all",
            "observation-audit-document-fill-all-all",
        ],
        credentials,
    )
    if user.is_admin:
        # 全都撈，原本的路
        result = await get_onsite_audit_score_audit_sessions_admin_page_service(
            search_query=search_query, limit=limit, offset=offset, order_by=order_by
        )
    elif user.type == "dongle" and page_type == "committee":  # dongle登入
        user = await check_user_perm(["onsite-audit-score-all-all"], credentials)
        # 只撈 audit_session 有 next_committee的場次
        next_committee_id = user.id
        search_query.update(
            {
                "audit_session_next_committees": {
                    "next_committee": {"id": {"_eq": next_committee_id}},
                    "is_selected": {"_eq": True},
                    "is_deleted": {"_eq": False},
                }
            }
        )
        result = await get_onsite_audit_score_audit_sessions_dongle_page_service(
            search_query=search_query, limit=limit, offset=offset, order_by=order_by
        )
    elif page_type in ["observer", "observation"]:  # SSO 及 帳號非admin登入
        # audit_session 撈對應的 next_committee or next_observer，有資料的欄位 role填入對應的直， observer or observation
        user = await check_user_perm(
            [
                "observer-audit-document-fill-all-all",
                "observation-audit-document-fill-all-all",
            ],
            credentials,
        )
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
        result = await get_onsite_audit_score_audit_sessions_sso_page_service(
            search_query=search_query,
            limit=limit,
            offset=offset,
            order_by=order_by,
            email=email,
        )
    else:
        return {"page": 1, "page_total": 1, "audit_sessions": []}

    count = result.get("count")
    audit_sessions = result.get("audit_sessions")

    return {
        "page": offset,
        "page_total": math.ceil(count["aggregate"]["count"] / limit),
        "audit_sessions": audit_sessions,
    }


async def get_onsite_audit_score_audit_sessions_admin_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict]
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_admin.gql",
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
        audit_session["role"] = "admin"

    return {"audit_sessions": audit_sessions, "count": count}


async def get_onsite_audit_score_audit_sessions_dongle_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict]
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_dongle.gql",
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
        audit_session["role"] = "committee"

    return {"audit_sessions": audit_sessions, "count": count}


async def get_onsite_audit_score_audit_sessions_sso_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict], email: str
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_sso.gql",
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
            audit_session["role"] = "observation"
        elif len(audit_session_next_observers) > 0:
            audit_session["role"] = "observer"
        else:
            logger.error("該稽核場次沒有觀摩人員 或 觀察員")
            audit_session["role"] = "no_one"

    return {"audit_sessions": audit_sessions, "count": count}


async def get_feedback_forms_page_service(
    audit_session_id: UUID,
    page_type: OnsiteAuditScorePageType,
    queried_user_id: UUID | None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetOnsiteAuditScoreFeedbackData:
    """當用戶進入稽核發現及評分，點選心得回饋表填寫後，依照用戶權限拿取 心得回饋表 相關資料。
    Args:
        audit_session_id (UUID): 受稽稽核機場次ID。
        user_id (UUID): 用戶ID。
        queried_user_id(UUID): 撈取的用戶填寫ID。
        page_type (OnsiteAuditScorePageType): 用戶填寫頁面，可能為 "committee"、"observer"及"observation"。
    Returns:
        dict:{
            audit_session_id (UUID): 受稽稽核機場次ID。
            feedback_forms(list[dict]): 當用戶角色為admin，回傳該場次page_type的所有用戶的心得回饋表列表。
            queried_users(list[dict]): 當用戶角色為admin，回傳該場次page_type的用戶列表。
            queried_user_id(UUID): 撈取的用戶填寫ID。
        }
    """

    resp_data = {"audit_session_id": str(audit_session_id)}
    perm_code = [
        "observer-audit-document-fill-all-all",
        "observation-audit-document-fill-all-all",
    ]
    user = await check_user_perm(perm_code, credentials)
    queried_users = await get_effective_user_list(user, audit_session_id, page_type)
    if not queried_users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to query users for audit session {audit_session_id} and page type {page_type}",
        )
    if not queried_user_id:
        queried_user_id = queried_users[0].get("id")
    queried_user = await get_effective_user(
        audit_session_id, queried_user_id, page_type
    )
    if page_type == "observer":
        await check_user_perm(["observer-audit-document-fill-all-all"], credentials)
        resp_data["feedback_forms"] = await get_observer_feedback_data(
            audit_session_id, queried_user_id
        )
    elif page_type == "observation":
        await check_user_perm(["observation-audit-document-fill-all-all"], credentials)
        resp_data["feedback_forms"] = await get_observation_feedback_data(
            audit_session_id, queried_user_id
        )
    resp_data["queried_user"] = queried_user
    resp_data["queried_users"] = queried_users
    return resp_data


async def get_observer_feedback_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> list[FeedbackForm]:

    async with get_gql_client() as c:
        observer_feedback_resp = await c.execute(
            "app/onsite_audit_score/gql/get_feedback_forms_by_audit_session_id_editor_id_and_editor_type.gql",
            {
                "audit_session_id": str(audit_session_id),
                "editor_id": str(user_id),
                "editor_type": "observer",
            },
        )
    feedback_list = (
        observer_feedback_resp.get("feedback_forms", [])
        if isinstance(observer_feedback_resp, dict)
        else []
    )
    return [FeedbackForm(**item) for item in feedback_list]


async def get_observation_feedback_data(
    audit_session_id: UUID,
    user_id: UUID,
) -> list[FeedbackForm]:
    async with get_gql_client() as c:
        observation_feedback_resp = await c.execute(
            "app/onsite_audit_score/gql/get_feedback_forms_by_audit_session_id_editor_id_and_editor_type.gql",
            {
                "audit_session_id": str(audit_session_id),
                "editor_id": str(user_id),
                "editor_type": "observation",
            },
        )
    feedback_list = (
        observation_feedback_resp.get("feedback_forms", [])
        if isinstance(observation_feedback_resp, dict)
        else []
    )
    return [FeedbackForm(**item) for item in feedback_list]


async def get_user_fill_status(audit_session_id: str, user_page: str) -> dict:
    """
    取得指定使用者在某場稽核的填報狀態

    Args:
        audit_session_id (str): 稽核場次 ID
        user_page (str): 查詢的使用者類型，可能值為 "committee"、"observer" 或 "observation"

    Returns:
        dict: 使用者填報狀態的字典，鍵為 user_id，值為對應的填報狀態資料
    """

    async with get_gql_client() as c:
        user_fill_status_resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_fill_status_by_audit_session_id.gql",
            {
                "audit_session_id": audit_session_id,
                "user_type": user_page,
            },
        )
    user_fill_status = user_fill_status_resp.get("onsite_audit_score_fill_status")

    fill_status_dict = {item["user_id"]: item for item in user_fill_status}
    return fill_status_dict
