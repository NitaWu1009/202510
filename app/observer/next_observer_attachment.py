import logging
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import MEDIA_DIR, NEXT_OBSERVER_DIR
from app.observer.observer_graphql import (
    get_next_observer_attachment,
    get_next_observer_by_id,
    upload_next_observer_attachment,
)
from app.observer.schema import AttachmentType
from app.oidc.auth import check_user_perm

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def save_document(fpath: Path, file: UploadFile):
    """寫入檔案"""
    # 確保目錄存在
    fpath.parent.mkdir(parents=True, exist_ok=True)
    with open(fpath, "wb") as f:
        content = await file.read()
        f.write(content)


async def upload_attachment(
    next_observer_id: UUID,
    type: AttachmentType,
    year: int,
    file: UploadFile,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """上傳年度觀察員的附件檔案（個資同意書或保密切結書）"""
    # 驗證權限
    await check_user_perm(
        ["observer-management-all-all", "observer-management-update-upload"],
        credentials,
    )

    # 檢查觀察員是否存在
    await get_next_observer_by_id(next_observer_id)

    # 檢查檔案是否為PDF格式
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed",
        )

    # 獲取當前時間戳
    timestamp = int(datetime.now(timezone.utc).timestamp())

    # 建立存儲路徑 (格式: NEXT_OBSERVER_DIR / str(next_observer_id) / {year})
    base_path = Path(NEXT_OBSERVER_DIR, str(next_observer_id), str(year))
    base_path.mkdir(parents=True, exist_ok=True)

    # 組合檔名 {type}_{timestamp}_{file.filename}
    fname = f"{type.value}_{timestamp}_{file.filename}"
    file_path = Path(base_path, fname)

    # 儲存檔案
    await save_document(file_path, file)

    try:
        # 檢查是否已經有紀錄，若有則更新，若無則新增
        attachment = await upload_next_observer_attachment(
            next_observer_id=str(next_observer_id),
            fname=fname,
            fpath=file_path.relative_to(MEDIA_DIR).as_posix(),
            type=type.value,
            year=year,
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


async def download_attachment(
    next_observer_id: UUID,
    type: AttachmentType,
    year: int,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> StreamingResponse:
    """下載年度觀察員的附件檔案（個資同意書或保密切結書）"""
    # 驗證權限
    await check_user_perm(
        ["observer-management-all-all", "observer-management-read-download"],
        credentials,
    )

    # 檢查觀察員是否存在
    await get_next_observer_by_id(next_observer_id)

    # 取得特定年份的附件記錄
    attachment = await get_next_observer_attachment(next_observer_id, type.value, year)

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
