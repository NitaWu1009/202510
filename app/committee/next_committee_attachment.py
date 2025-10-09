import logging
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials

from app.committee.committee_attachment import save_document
from app.committee.committee_graphql import (
    get_next_committee_attachment,
    upload_next_committee_attachment,
)
from app.committee.schema import AttachmentType
from app.core.config import MEDIA_DIR, NEXT_COMMITTEE_DIR
from app.helper.graphql.client import get_gql_client

logger = logging.getLogger(__name__)


async def get_next_committee_by_pk(next_committee_id: UUID) -> dict:
    """取得指定 ID 的稽核委員詳細資料"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/get_next_committee_by_id.gql",
                {"id": str(next_committee_id)},
            )

        committee = resp.get("next_committees_by_pk")
        if not committee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="next committee not found"
            )

        return committee
    except Exception as e:
        logger.error(f"Error fetching committee data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve committee data",
        )


async def upload_next_attachment(
    next_committee_id: UUID,
    type: AttachmentType,
    audit_year: int,
    file: UploadFile,
    credentials: HTTPAuthorizationCredentials,
) -> dict:
    """上傳下屆委員的個資同意書或保密切結書"""

    await get_next_committee_by_pk(next_committee_id)

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed",
        )

    # 獲取當前時間戳
    timestamp = int(datetime.now(timezone.utc).timestamp())

    base_path = Path(NEXT_COMMITTEE_DIR, str(next_committee_id), str(audit_year))
    base_path.mkdir(parents=True, exist_ok=True)

    # Prepare file path and name
    fname = f"{type.value}_{timestamp}_{file.filename}"
    file_path = Path(base_path, fname)

    # 儲存檔案
    await save_document(file_path, file)

    try:
        # 檢查是否已經有紀錄，若有則更新，若無則新增
        attachment = await upload_next_committee_attachment(
            next_committee_id=str(next_committee_id),
            fname=fname,
            fpath=file_path.relative_to(MEDIA_DIR).as_posix(),
            type=type.value,
            audit_year=audit_year,
        )

        if not attachment:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to record file information",
            )

        return attachment
    except Exception as e:
        logger.error(f"Error uploading attachment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload attachment",
        )


async def download_next_attachment(
    next_committee_id: UUID,
    type: AttachmentType,
    year: int,
    credentials: HTTPAuthorizationCredentials,
) -> StreamingResponse:
    """下載下屆委員的個資同意書或保密切結書"""

    await get_next_committee_by_pk(next_committee_id)

    attachment = await get_next_committee_attachment(
        next_committee_id, type.value, year
    )

    file_path = Path(MEDIA_DIR, attachment["fpath"])
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found: {attachment['fname']}",
        )

    def file_iterator():
        with open(file_path, "rb") as file:
            yield from file

    # 建立回應
    response = StreamingResponse(file_iterator(), media_type="application/pdf")
    response.headers["Content-Disposition"] = "attachment; filename*=utf-8''{}".format(
        quote(attachment["fname"])
    )

    return response
