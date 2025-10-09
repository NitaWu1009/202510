"""
Audit Session Attachment Module

Handles file uploading and downloading for audit session attachments.
"""

import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import AUDIT_SESSIONS_DIR, MEDIA_DIR
from app.data_search.schemas import ALLOW_EXT
from app.oidc.auth import check_user_perm

from .audit_sessions_graphql import (
    check_audit_session_attachment_exists,
    get_session_attachment_type,
    upload_audit_session_attachment,
)

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def save_document(fpath: Path, file: UploadFile) -> None:
    """Write file to disk"""
    # Ensure directory exists
    fpath.parent.mkdir(parents=True, exist_ok=True)
    with open(fpath, "wb") as f:
        content = await file.read()
        f.write(content)


async def upload_attachment(
    audit_sessions_id: UUID | None,
    session_attachment_type_id: UUID,
    file: UploadFile,
    attachment_id: UUID | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Upload an attachment file for an audit session"""
    # Permission check is commented out as per requirements
    await check_user_perm(["audit-session-management-all-all"], credentials)

    # Check if attachment type exists
    attachment_type = await get_session_attachment_type(session_attachment_type_id)
    if not attachment_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Attachment type with ID {session_attachment_type_id} not found",
        )

    # Check if file is PDF

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOW_EXT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Type allow: {','.join(ALLOW_EXT)}",
        )

    # Get current timestamp
    timestamp = int(datetime.now(timezone.utc).timestamp())

    # Build storage path based on attachment type
    base_path = Path(AUDIT_SESSIONS_DIR, attachment_type["name"])
    base_path.mkdir(parents=True, exist_ok=True)

    # Create filename with timestamp to ensure uniqueness
    fname = f"{timestamp}_{file.filename}"
    file_path = Path(base_path, fname)

    # Save file to disk
    await save_document(file_path, file)

    try:
        # Check if we're updating an existing attachment or creating a new one
        if attachment_id:
            # ID provided - assume we're updating an existing attachment
            attachment = await upload_audit_session_attachment(
                attachment_id=str(attachment_id),
                fname=fname,
                fpath=file_path.relative_to(MEDIA_DIR).as_posix(),
            )
        elif audit_sessions_id:
            # No ID but audit_sessions_id provided - check if an attachment of this type exists
            existing_attachment = await check_audit_session_attachment_exists(
                audit_sessions_id=str(audit_sessions_id),
                session_attachment_type_id=str(session_attachment_type_id),
            )
            if existing_attachment and attachment_type["name"] not in [
                "簽到表",
                "領據",
                "稽核報告",
            ]:
                # Update existing attachment
                attachment = await upload_audit_session_attachment(
                    attachment_id=existing_attachment["id"],
                    fname=fname,
                    fpath=file_path.relative_to(MEDIA_DIR).as_posix(),
                )
            else:
                # Create new attachment
                attachment = await upload_audit_session_attachment(
                    audit_sessions_id=str(audit_sessions_id),
                    session_attachment_type_id=str(session_attachment_type_id),
                    fname=fname,
                    fpath=file_path.relative_to(MEDIA_DIR).as_posix(),
                )
        else:
            # Neither ID nor audit_sessions_id provided
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Either audit_sessions_id or attachment_id must be provided",
            )

        if not attachment:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to record file information",
            )

        return attachment
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading attachment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload attachment: {str(e)}",
        )
