"""
Pre Audit Prepare Mail information
"""

import logging
from datetime import date
from uuid import UUID

from fastapi import HTTPException, status

from app.audit_email.resources import fill_callback_url
from app.audit_sessions.audit_sessions_graphql import (
    check_access_code_exists,
    insert_access_code,
)
from app.helper.code_generator import generate_secure_code, get_expiration_date
from app.helper.graphql.client import get_gql_client

from .schemas import (
    MailData,
    MailToCommitteeParams,
    MailToObservationParams,
    MailToObserverParams,
)

logger = logging.getLogger(__name__)


async def get_mail_by_audit_session_id_and_mgmt_code(
    audit_session_id: UUID,
    mgmt_code: str,
) -> MailData:
    """取出行前通知信的信件原始內容"""
    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/pre_audit_notification/gql/get_audit_session.gql",
            {"id": str(audit_session_id)},
        )

    audit_session = check_resp.get("audit_sessions_by_pk")
    if not audit_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核場次不存在"
        )

    on_site_audit_date = date.fromisoformat(audit_session.get("on_site_audit_date"))

    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/pre_audit_notification/gql/get_audit_session_mgmt_by_year_code.gql",
            {"year": str(on_site_audit_date.year), "code": mgmt_code},
        )

    audit_document_mgmt = check_resp.get("audit_document_mgmt")

    if not audit_document_mgmt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="行前通知信(稽核委員)不存在"
        )

    return {
        "topic": audit_document_mgmt[0].get("audit_emails")[0].get("topic"),
        "content": audit_document_mgmt[0].get("audit_emails")[0].get("content"),
    }


async def get_audit_session_include_auditors_authority_committees_by_id_and_next_committee_id(
    audit_session_id: UUID,
    next_committee_id: UUID,
) -> MailToCommitteeParams:
    """取出行前通知信稽核委員的相關資料，用來取代信件裡的參數以生出正式內容"""
    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/pre_audit_notification/gql/get_audit_session_include_auditors_authority_and_committees_by_id_and_next_committee_id.gql",
            {
                "id": str(audit_session_id),
                "next_committee_id": str(next_committee_id),
                "type": "committee",
            },
        )

    audit_session = check_resp.get("audit_sessions")
    if not audit_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核場次不存在"
        )

    result = audit_session[0]
    contact_info = ""
    if result.get("audit_session_auditors"):
        audit_session_auditors = result.get("audit_session_auditors")
        if audit_session_auditors:
            auditor = audit_session_auditors[0].get("auditor")
            if auditor:
                contact_info = auditor.get("phone_number", "")

    if not result.get("audit_session_next_committees"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核委員不存在"
        )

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
        next_committee_id=next_committee_id, code=code, expired_at=expired_at
    )

    facets = ""
    committees = result.get("audit_session_next_committees")
    if committees:
        next_committee = committees[0].get("next_committee")
        if next_committee:
            dimension = next_committee.get("dimension")
            if dimension:
                facets = dimension.get("name", "")

    mail_params = {
        "template_params": fill_callback_url(
            {
                "audit_date": result["on_site_audit_date"],
                "audit_agency": result["authority"]["authority_name"],
                "access_code": code,
                "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                "meeting_address": f"{result['meet_addr_city']}{result['meet_addr_dist']}{result['meet_addr_road']}",
                "contact_info": contact_info,
                "link_member_fill_pre": "",
                "facets": facets,
            }
        ),
        "subject_params": {
            "audit_date": result["on_site_audit_date"],
            "audit_agency": result["authority"]["authority_name"],
        },
    }

    return mail_params


async def get_audit_session_include_auditors_authority_observers_by_id_and_next_observer_id(
    audit_session_id: UUID,
    next_observer_id: UUID,
) -> MailToObserverParams:
    """取出行前通知信觀察員的相關資料，用來取代信件裡的參數以生出正式內容"""
    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/pre_audit_notification/gql/get_audit_session_include_auditors_authority_and_observers_by_id_and_next_observer_id.gql",
            {
                "id": str(audit_session_id),
                "next_observer_id": str(next_observer_id),
            },
        )

    audit_session = check_resp.get("audit_sessions")
    if not audit_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核場次不存在"
        )

    result = audit_session[0]

    contact_info = ""
    if result.get("audit_session_auditors"):
        audit_session_auditors = result.get("audit_session_auditors")
        if audit_session_auditors:
            auditor = audit_session_auditors[0].get("auditor")
            if auditor:
                contact_info = auditor.get("phone_number", "")

    if not result.get("audit_session_next_observers"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="觀察員不存在"
        )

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
        next_observer_id=next_observer_id, code=code, expired_at=expired_at
    )

    facets = ""
    committees = result.get("audit_session_next_committees")
    if committees:
        next_committee = committees[0].get("next_committee")
        if next_committee:
            dimension = next_committee.get("dimension")
            if dimension:
                facets = dimension.get("name", "")

    mail_params = {
        "template_params": fill_callback_url(
            {
                "audit_date": result["on_site_audit_date"],
                "audit_agency": result["authority"]["authority_name"],
                "meeting_address": f"{result['meet_addr_city']}{result['meet_addr_dist']}{result['meet_addr_road']}",
                "contact_info": contact_info,
                "access_code": code,
                "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                "link_observation_fill_pre": "",
                "link_observer_fill_pre": "",
                "facets": facets,
            }
        ),
        "subject_params": {
            "audit_date": result["on_site_audit_date"],
            "audit_agency": result["authority"]["authority_name"],
        },
    }

    return mail_params


async def get_audit_session_include_auditors_authority_observatoins_by_id_and_next_observations_id(
    audit_session_id: UUID,
    next_committee_id: UUID,
) -> MailToObservationParams:
    """取出行前通知信觀摩人員的相關資料，用來取代信件裡的參數以生出正式內容"""
    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/pre_audit_notification/gql/get_audit_session_include_auditors_authority_and_committees_by_id_and_next_committee_id.gql",
            {
                "id": str(audit_session_id),
                "next_committee_id": str(next_committee_id),
                "type": "visitor",
            },
        )

    audit_session = check_resp.get("audit_sessions")
    if not audit_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核場次不存在"
        )

    result = audit_session[0]

    contact_info = ""
    if result.get("audit_session_auditors"):
        audit_session_auditors = result.get("audit_session_auditors")
        if audit_session_auditors:
            auditor = audit_session_auditors[0].get("auditor")
            if auditor:
                contact_info = auditor.get("phone_number", "")

    if not result.get("audit_session_next_committees"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="觀摩人員不存在"
        )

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
        next_committee_id=next_committee_id, code=code, expired_at=expired_at
    )

    facets = ""
    committees = result.get("audit_session_next_committees")
    if committees:
        next_committee = committees[0].get("next_committee")
        if next_committee:
            dimension = next_committee.get("dimension")
            if dimension:
                facets = dimension.get("name", "")

    mail_params = {
        "template_params": fill_callback_url(
            {
                "audit_date": result["on_site_audit_date"],
                "audit_agency": result["authority"]["authority_name"],
                "access_code": code,
                "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                "meeting_address": f"{result['meet_addr_city']}{result['meet_addr_dist']}{result['meet_addr_road']}",
                "contact_info": contact_info,
                "link_observation_fill_pre": "/api/observeration/inquires",
                "link_observer_fill_pre": "/api/observer/inquires",
                "facets": facets,
            }
        ),
        "subject_params": {
            "audit_date": result["on_site_audit_date"],
            "audit_agency": result["authority"]["authority_name"],
        },
    }

    return mail_params


async def get_audit_session_include_auditors_authority_other_workers_by_id_and_audt_session_other_worker_id(
    audit_session_id: UUID,
    audit_session_other_worker_id: UUID,
) -> MailToObservationParams:
    """取出行前通知信其他工作人員的相關資料，用來取代信件裡的參數以生出正式內容"""
    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/pre_audit_notification/gql/get_audit_session_include_auditors_authority_and_other_workers_by_id_and_audit_session_other_worker_id.gql",
            {
                "id": str(audit_session_id),
                "audit_session_other_worker_id": str(audit_session_other_worker_id),
            },
        )

    audit_session = check_resp.get("audit_sessions")
    if not audit_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核場次不存在"
        )

    result = audit_session[0]

    contact_info = ""
    if result.get("audit_session_auditors"):
        audit_session_auditors = result.get("audit_session_auditors")
        if audit_session_auditors:
            auditor = audit_session_auditors[0].get("auditor")
            if auditor:
                contact_info = auditor.get("phone_number", "")

    if not result.get("audit_session_other_workers"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="其他工作人員不存在"
        )

    facets = ""
    audit_session_other_workers = result.get("audit_session_other_workers")
    audit_session_other_worker = audit_session_other_workers[0]
    committee_type = audit_session_other_worker.get("committee_type")
    if committee_type:
        facets = committee_type.get("name", "")

    mail_params = {
        "template_params": fill_callback_url(
            {
                "audit_date": result["on_site_audit_date"],
                "audit_agency": result["authority"]["authority_name"],
                "meeting_address": f"{result['meet_addr_city']}{result['meet_addr_dist']}{result['meet_addr_road']}",
                "contact_info": contact_info,
                "link_observation_fill_pre": "",
                "link_observer_fill_pre": "",
                "facets": facets,
            }
        ),
        "subject_params": {
            "audit_date": result["on_site_audit_date"],
            "audit_agency": result["authority"]["authority_name"],
        },
    }

    return mail_params
