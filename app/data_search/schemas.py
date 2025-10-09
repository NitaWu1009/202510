from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel

ALLOW_EXT = (".pdf", ".dox", ".docx", ".xlsx", ".xls", ".odt", ".ods", ".csv", ".rtf")


class DataSearchOrderItem(StrEnum):
    source = "source"
    search_count = "search_count"
    authority_name = "authority_name"
    highter_name = "highter_name"
    central_name = "central_name"
    agency = "agency"
    level = "level"
    doc_updated_at = "doc_updated_at"
    data_date = "data_date"
    created_at = "created_at"


class UploadDoc(BaseModel):
    """上傳資料檢索文件"""

    source_id: UUID
    authority_id: UUID
    data_date: date


class DocResp(BaseModel):
    id: UUID
    data_date: date
    fname: str
    download_url: str
    search_count: int
    authority_name: str
    highter_name: str | None
    central_name: str | None
    level: str
    source: str
    agency: str
    created_at: datetime
    doc_updated_at: datetime


class SearchDocResp(BaseModel):
    page_total: int
    page: int
    data: list[DocResp]


class UploadMutiResp(BaseModel):
    failed_filename: list[str] = []
    detail: str


class DownloadWithIdReq(BaseModel):
    ids: list[UUID]
