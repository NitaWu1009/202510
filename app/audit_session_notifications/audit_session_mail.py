"""
Audit Session notification mail Attachment Module

Handles file uploading and downloading for audit session notification mail attachments.
"""

import logging
from datetime import date, datetime, timezone
from pathlib import Path
from string import Template
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from markupsafe import Markup

from app.audit_email.resources import fill_callback_url
from app.core.config import AUDIT_SESSION_NOTIFICATIONS_DIR, MEDIA_DIR
from app.helper.generate.file import save_document
from app.helper.graphql.client import get_gql_client

from .schema import UploadFileData

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def create_audit_session_mail(
    audit_session_id: UUID,
    on_site_audit_date: str,
) -> bool:
    """建立稽核場次 audit_session 時，順便建立受稽機關通知信"""
    on_site_audit_date = date.fromisoformat(on_site_audit_date)

    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_mgmt_by_year_code.gql",
            {"year": str(on_site_audit_date.year), "code": "auditee_fill_notification"},
        )

    audit_document_mgmt = check_resp.get("audit_document_mgmt")

    if not audit_document_mgmt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="受稽機關通知信不存在"
        )

    today = date.today()

    if today > on_site_audit_date:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="實地稽核日期已過"
        )

    params = fill_callback_url(
        {
            "over_date": today,
            "link_place_fill": "",
        }
    )
    params["link_place_fill"] = Markup(
        f'<a href="{params["link_place_fill"]}">資安署稽核資料分析平臺</a>'
    )
    content = (
        audit_document_mgmt[0]
        .get("audit_emails")[0]
        .get("content")
        .replace("{{ ", "${")
        .replace(" }}", "}")
    )
    template = Template(content)
    content = template.substitute(**(params) or {})

    creating_audit_session_mail = {
        "audit_session_id": str(audit_session_id),
        "topic": audit_document_mgmt[0].get("audit_emails")[0].get("topic"),
        "content": content,
        "over_date": today,
    }

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_session_notifications/gql/create_audit_session_mail.gql",
            {"object": creating_audit_session_mail},
        )

    created_audit_session_mail = resp.get("insert_audit_session_mails_one")

    return True if created_audit_session_mail else False


async def upload_attachments(
    audit_session_mail_id: UUID,
    files: list[UploadFile],
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> list[UploadFileData]:
    """上傳受稽機關通知信的附件"""
    # Check if audit session mail exists
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_mail_include_not_deleted_attachments_by_id.gql",
            {"id": str(audit_session_mail_id), "is_deleted": False},
        )

    audit_session_mail = check_resp.get("audit_session_mails_by_pk")
    if not audit_session_mail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="受稽機關通知信不存在"
        )

    timestamp = int(datetime.now(timezone.utc).timestamp())
    base_path = Path(AUDIT_SESSION_NOTIFICATIONS_DIR)
    base_path.mkdir(parents=True, exist_ok=True)

    saved_attachments = []

    for file in files:
        fname = f"{timestamp}_{file.filename}"
        file_path = Path(base_path, fname)
        await save_document(file_path, file)

        try:
            uploading_attachment = {
                "audit_session_mail_id": str(audit_session_mail_id),
                "fname": fname,
                "fpath": file_path.relative_to(MEDIA_DIR).as_posix(),
            }
            async with get_gql_client() as c:
                check_resp = await c.execute(
                    "app/audit_session_notifications/gql/upload_audit_session_mail_attachment.gql",
                    {"object": uploading_attachment},
                )
            attachment = check_resp.get("insert_audit_session_mail_attachments_one")

            if not attachment:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to record file information for {file.filename}",
                )

            saved_attachments.append(attachment)

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error uploading attachment {file.filename}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload attachment {file.filename}: {str(e)}",
            )

    return saved_attachments
