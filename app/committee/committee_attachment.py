import logging
from pathlib import Path

from fastapi import UploadFile
from fastapi.security import HTTPBearer

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def save_document(fpath: Path, file: UploadFile):
    """寫入檔案"""
    # 確保目錄存在
    fpath.parent.mkdir(parents=True, exist_ok=True)
    with open(fpath, "wb") as f:
        content = await file.read()
        f.write(content)
