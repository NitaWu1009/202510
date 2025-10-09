from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime


class GetAuditSessionsInput(BaseModel):
    """查詢稽核場次的分頁請求格式"""

    limit: int
    offset: int
    sort_by: str | None = Field(default="on_site_audit_date", description="排序欄位")
    sort_order: str | None = Field(
        default="desc", description="排序方式，'asc' 或 'desc'"
    )
    authority_name: str | None = None
    higher_name: str | None = None
    central_name: str | None = None
    keyword: str | None = None


class HasuraGetAuditSessionsArgsReq(HasuraActionMixin):
    input: GetAuditSessionsInput


class AuditSessionsDataResponse(BaseModel):
    audit_sessions: list[dict] = Field(
        default_factory=list, description="符合條件的稽核場次資料"
    )
    page: int
    page_total: int


class GetAuditSessionsDataResponse(GenericResponse):
    """列出符合的稽核場次資料"""

    data: AuditSessionsDataResponse | None = None


class GetTechnicalInspectionInput(BaseModel):
    """檢查audit session的 id格式"""

    audit_session_id: UUID = Field(default=None, description="稽核場次ID，UUID格式")


class HasuraGetTechnicalInspectionArgsReq(HasuraActionMixin):
    input: GetTechnicalInspectionInput


class TechnicalInspectionDataResponse(BaseModel):
    """檢查回傳technical inspection的資料格式"""

    audit_session_id: UUID = Field(default=None, description="稽核場次ID")
    technical_inspection_category: list[dict] = Field(
        default_factory=list, description="技術檢測項目資料"
    )


class GetTechnicalInspectionDataResponse(GenericResponse):
    """列出該稽核場次的技術檢測資料"""

    data: TechnicalInspectionDataResponse | None = None


class PostTechnicalInspectionInput(BaseModel):
    """檢查更新technical inspection的 id格式"""

    audit_session_id: UUID = Field(default=None, description="稽核場次ID，UUID格式")
    is_completed: bool = Field(default=False, description="是否已完成填寫技術檢測發現")
    technical_inspection_entries: list[dict] = Field(
        default_factory=list, description="用戶填寫的技術檢測發現列表"
    )
    technical_inspection_item_scores: list[dict] = Field(
        default_factory=list, description="用戶填寫的技術檢測小項評分"
    )


class HasuraPostTechnicalInspectionArgsReq(HasuraActionMixin):
    input: PostTechnicalInspectionInput


class TechnicalInspectionListResponse(BaseModel):
    """檢查回傳technical inspection的資料格式"""

    is_completed: bool = Field(default=False, description="是否已完成填寫技術檢測發現")
    audit_session_id: UUID = Field(default=None, description="稽核場次ID")
    technical_inspection_entries: bool = Field(
        default=False, description="是否有更新用戶填寫的技術檢測發現列表"
    )
    technical_inspection_item_scores: bool = Field(
        default=False, description="是否有更新用戶填寫的技術檢測小項評分"
    )


class UpsertTechnicalInspectionListResponse(GenericResponse):
    """回傳更新的技術檢測資料"""

    data: TechnicalInspectionListResponse | None = None
