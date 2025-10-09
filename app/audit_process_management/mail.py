"""
Pre Audit Prepare Mail information
"""

import logging
from datetime import date
from uuid import UUID

from fastapi import HTTPException, status
from markupsafe import Markup

from app.audit_email.resources import fill_callback_url, get_mail_detail
from app.audit_email.schema import MailType
from app.helper.graphql.client import get_gql_client
from app.utils.audit_process_management_task_service import (
    get_audit_process_management_tasks_service,
)
from app.utils.authority_service import get_authority_by_id
from app.utils.email_sender import send_email
from app.utils.schema import UserRole

from .schema import AuditProcessManagementTaskMail

logger = logging.getLogger(__name__)


async def send_audit_control_notification_to_authority_by_audit_session_id_and_tasks(
    audit_process_management_tasks: list[AuditProcessManagementTaskMail],
) -> list[AuditProcessManagementTaskMail]:
    """寄送管考通知信"""
    for audit_process_management_task in audit_process_management_tasks:
        if isinstance(audit_process_management_task, dict):
            task_id = str(audit_process_management_task["id"])
        else:
            task_id = str(audit_process_management_task.id)

        # 取得管考
        audit_process_management_tasks = (
            await get_audit_process_management_tasks_service(id=task_id)
        )

        if not audit_process_management_tasks:
            logger.error(
                f"取得管考 task_id: {task_id}, audit_process_management_task不存在"
            )
            continue

        audit_process_management_task = audit_process_management_tasks[0]
        year = audit_process_management_task.get("year")
        authority_id = audit_process_management_task.get("authority_id")
        audit_agency = audit_process_management_task.get("authority_name")
        audit_date = audit_process_management_task.get("audit_date")
        fill_date_from = audit_process_management_task.get("fill_date_from")
        fill_date_to = audit_process_management_task.get("fill_date_to")

        # 取得受稽機關稽催信信件範本
        the_mail_detail = await get_mail_detail(
            year=year,
            mail_type=MailType.audit_control_notification,
        )
        # 取得 authority
        authority = await get_authority_by_id(authority_id)
        sent_audit_process_management_tasks = []
        template_params = fill_callback_url(
            {
                "link_management_assessment": "",
                "audit_agency": audit_agency,
                "audit_date": audit_date,
                "management_assessment_filldate": f"{fill_date_from}-{fill_date_to}",
            }
        )
        template_params["link_management_assessment"] = Markup(
            f'<a href="{template_params["link_management_assessment"]}">資安署稽核資料分析平臺</a>'
        )

        is_sent = await send_email(
            recipient=authority.get("email", ""),
            subject=the_mail_detail.topic,
            db_content=the_mail_detail.content,
            subject_params={
                "management_assessment_year": year,
                "audit_agency": audit_agency,
            },
            template_params=template_params,
        )

        if is_sent:
            sent_audit_process_management_tasks.append({"id": task_id})

    return sent_audit_process_management_tasks


async def send_superior_notification_to_authority(
    audit_session_id: UUID,
    audit_date: date,
    fill_date_from: date,
    fill_date_to: date,
    audit_process_management_task_id: UUID,
) -> list[dict]:
    """寄上級機關審核通知信給上級機關聯絡人審核"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session.gql",
            {"id": audit_session_id},
        )

    audit_sessions = resp.get("audit_sessions")
    if not audit_sessions:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="稽核場次不存在",
        )

    audit_session = audit_sessions[0]

    on_site_audit_date = date.fromisoformat(audit_session.get("on_site_audit_date"))

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session_mgmt_by_year_code.gql",
            {"year": on_site_audit_date.year, "code": "superior_review_notification"},
        )

    audit_document_mgmt = resp.get("audit_document_mgmt")

    if not audit_document_mgmt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="通知上級機關審核通知信不存在"
        )

    email = audit_document_mgmt[0].get("audit_emails")[0]
    authority_id = audit_session.get("authority", {}).get("id")

    authority = await get_authority_by_id(authority_id)
    authority_type = authority.get("authority_type")
    if (
        authority_type == "公務機關"
    ):  # type_name 公務機關 -> 鎖定 higher_name _eq authority_name
        queried_authority_id = authority.get("highter_authority_id")
    else:
        queried_authority_id = authority.get("central_authority_id")

    # 取得受通知機關
    recipient_authority = await get_authority_by_id(queried_authority_id)
    template_params = fill_callback_url(
        {
            "link_management_assessment_sign1": "",
            "audit_agency": authority.get("authority_name"),
            "audit_date": audit_date,
            "management_assessment_filldate": f"{fill_date_from}-{fill_date_to}",
        }
    )
    template_params["link_management_assessment_sign1"] = Markup(
        f'<a href="{template_params["link_management_assessment_sign1"]}">資安署稽核資料分析平臺</a>'
    )

    is_sent = await send_email(
        recipient=recipient_authority.get("email", ""),
        subject=email.get("topic"),
        db_content=email.get("content"),
        subject_params={
            "management_assessment_year": on_site_audit_date.year,
            "audit_agency": authority.get("authority_name"),
        },
        template_params=template_params,
    )

    sent_recipients = []

    if is_sent:
        sent_recipients.append(audit_process_management_task_id)

    return sent_recipients


async def send_competent_notification_to_authority(
    audit_session_id: UUID,
    audit_date: date,
    fill_date_from: date,
    fill_date_to: date,
    audit_process_management_task_id: UUID,
) -> list[dict]:
    """寄主管機關審核通知信給主管機關聯絡人審核"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session.gql",
            {"id": audit_session_id},
        )

    audit_sessions = resp.get("audit_sessions")
    if not audit_sessions:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="稽核場次不存在",
        )

    audit_session = audit_sessions[0]
    auditor = audit_session.get("auditor")

    on_site_audit_date = date.fromisoformat(audit_session.get("on_site_audit_date"))

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session_mgmt_by_year_code.gql",
            {"year": on_site_audit_date.year, "code": "superior_review_notification"},
        )

    audit_document_mgmt = resp.get("audit_document_mgmt")

    if not audit_document_mgmt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="通知上級機關審核通知信不存在"
        )

    email = audit_document_mgmt[0].get("audit_emails")[0]
    authority = audit_session.get("authority", {})

    sent_agnecies = []
    template_params = fill_callback_url(
        {
            "link_management_assessment_sign1": "",
            "audit_agency": authority.get("authority_name"),
            "audit_date": audit_date,
            "management_assessment_filldate": f"{fill_date_from}-{fill_date_to}",
        }
    )
    template_params["link_management_assessment_sign1"] = Markup(
        f'<a href="{template_params["link_management_assessment_sign1"]}">資安署稽核資料分析平臺</a>'
    )

    is_sent = await send_email(
        recipient=auditor.get("email", ""),
        subject=email.get("topic"),
        db_content=email.get("content"),
        subject_params={
            "management_assessment_year": on_site_audit_date.year,
            "audit_agency": authority.get("authority_name"),
        },
        template_params=template_params,
    )

    if is_sent:
        sent_agnecies.append(audit_process_management_task_id)

    return sent_agnecies


async def send_agree_notification_to_authority(
    audit_session_id: UUID,
    audit_date: date,
    fill_date_from: date,
    fill_date_to: date,
    audit_process_management_task_id: UUID,
    is_agree: bool,
    type: str,
) -> list[dict]:
    """通知同意 or 不同意的通知信給機關聯絡人"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session.gql",
            {"id": audit_session_id},
        )

    audit_sessions = resp.get("audit_sessions")
    if not audit_sessions:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="稽核場次不存在",
        )

    audit_session = audit_sessions[0]

    on_site_audit_date = date.fromisoformat(audit_session.get("on_site_audit_date"))

    code = (
        "audit_control_result_approval"
        if is_agree
        else "audit_control_result_rejection"
    )

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session_mgmt_by_year_code.gql",
            {"year": on_site_audit_date.year, "code": code},
        )

    audit_document_mgmt = resp.get("audit_document_mgmt")

    if not audit_document_mgmt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="通知上級機關審核通知信不存在"
        )

    email = audit_document_mgmt[0].get("audit_emails")[0]
    authority = audit_session.get("authority", {})

    # 取得機關聯絡人
    if type == UserRole.central_authority:
        audit_central = authority.get("central_name")
    else:
        audit_central = authority.get("highter_name")
    sent_agnecies = []
    template_params = fill_callback_url(
        {
            "link_management_assessment": "",
            "audit_agency": authority.get("authority_name"),
            "audit_date": audit_date,
            "audit_central": audit_central,
        }
    )
    template_params["link_management_assessment"] = Markup(
        f'<a href="{template_params["link_management_assessment"]}">資安署稽核資料分析平臺</a>'
    )

    is_sent = await send_email(
        recipient=authority.get("email", ""),
        subject=email.get("topic"),
        db_content=email.get("content"),
        subject_params={
            "management_assessment_year": on_site_audit_date.year,
            "audit_agency": authority.get("authority_name"),
        },
        template_params=template_params,
    )

    if is_sent:
        sent_agnecies.append(audit_process_management_task_id)

    return sent_agnecies
