from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AuditSessionStatusEnum(StrEnum):
    """稽核場次狀態列舉"""

    DRAFT = "draft"  # 草稿
    ONGOING = "ongoing"  # 進行中
    COMPLETED = "completed"  # 已完成
    CANCELED = "canceled"  # 已取消


class AuthorityBase(BaseModel):
    """機關基本資訊"""

    id: UUID
    authority_name: str
    type_name: str
    security_level: str | None = None


class PhraseBase(BaseModel):
    """詞彙基本資訊"""

    id: UUID
    name: str


class AuditSessionBase(BaseModel):
    """稽核場次基本資訊"""

    authority_id: UUID
    on_site_audit_date: date | None = None
    ci_audit_date: date | None = None
    tech_audit_start_date: date | None = None
    tech_audit_end_date: date | None = None
    is_industry_control: bool = False
    is_tech_inspection: bool = False
    ci_domain_id: UUID | None = None
    audit_category_id: UUID | None = None
    audit_method_id: UUID | None = None
    audit_group_id: UUID | None = None
    comments: str | None = None
    budget: Decimal | None = None
    status: str = AuditSessionStatusEnum.DRAFT
    meet_addr_city: str | None = None
    meet_addr_dist: str | None = None
    meet_addr_road: str | None = None


class AuditSessionCreate(AuditSessionBase):
    """建立稽核場次的請求模型"""


class AuditSessionUpdate(BaseModel):
    """更新稽核場次的請求模型"""

    authority_id: UUID | None = None
    on_site_audit_date: date | None = None
    ci_audit_date: date | None = None
    tech_audit_start_date: date | None = None
    tech_audit_end_date: date | None = None
    is_industry_control: bool | None = None
    is_tech_inspection: bool | None = None
    ci_domain_id: UUID | None = None
    audit_category_id: UUID | None = None
    audit_method_id: UUID | None = None
    audit_group_id: UUID | None = None
    comments: str | None = None
    budget: Decimal | None = None
    status: str | None = None
    meet_addr_city: str | None = None
    meet_addr_dist: str | None = None
    meet_addr_road: str | None = None


class AuditSessionInDB(AuditSessionBase):
    """從資料庫返回的稽核場次模型"""

    id: UUID
    created_at: Any
    updated_at: Any
    updated_by: str
    authority: AuthorityBase
    ci_domain: PhraseBase | None = None
    audit_category: PhraseBase | None = None
    audit_method: PhraseBase | None = None
    audit_group: PhraseBase | None = None


class FeedbackItem(BaseModel):
    title: str
    due_date: date
    submission_date: date


class AuditSessionObserverScore(BaseModel):
    """觀察員評分"""

    id: UUID
    name: str
    authority_name: str | None = None
    score: int
    objective_score: int | None = None
    items: list[FeedbackItem]


class AuditSessionObserverScores(BaseModel):
    """觀察員評分 resp"""

    observer_scores: list[AuditSessionObserverScore]


class AuditSessionResponse(AuditSessionInDB):
    """返回給客戶端的稽核場次模型"""


class AuditSessionsPage(BaseModel):
    """分頁響應模型"""

    items: list[AuditSessionInDB]
    total: int
    page: int
    size: int
    pages: int


class AuditSessionFilter(BaseModel):
    """稽核場次過濾條件"""

    authority_id: UUID | None = None
    authority_name: str | None = None
    status: str | None = None
    on_site_audit_date_from: date | None = None
    on_site_audit_date_to: date | None = None
    ci_domain_id: UUID | None = None
    audit_category_id: UUID | None = None
    audit_method_id: UUID | None = None
    audit_group_id: UUID | None = None
    is_industry_control: bool | None = None
    is_tech_inspection: bool | None = None


class SessionAttachmentTypeBase(BaseModel):
    """Base model for session attachment type"""

    name: str


class SessionAttachmentTypeCreate(SessionAttachmentTypeBase):
    """Create model for session attachment type"""


class SessionAttachmentTypeInDB(SessionAttachmentTypeBase):
    """DB model for session attachment type"""

    id: UUID
    created_at: datetime = None
    updated_at: datetime = None

    class Config:
        orm_mode = True


class SessionAttachmentType(SessionAttachmentTypeInDB):
    """Response model for session attachment type"""


class AuditSessionAttachmentBase(BaseModel):
    """Base model for audit session attachment"""

    audit_sessions_id: UUID
    session_attachment_type_id: UUID
    fname: str
    fpath: str


class AuditSessionAttachmentCreate(AuditSessionAttachmentBase):
    """Create model for audit session attachment"""


class AuditSessionAttachmentInDB(AuditSessionAttachmentBase):
    """DB model for audit session attachment"""

    id: UUID
    created_at: datetime = None
    updated_at: datetime = None

    class Config:
        orm_mode = True


class AuditSessionAttachment(AuditSessionAttachmentInDB):
    """Response model for audit session attachment"""

    attachment_type: SessionAttachmentType | None = None


class InquiryType(StrEnum):
    next_committee = "next_committee"
    next_observer = "next_observer"


class SendInquiryMailInput(BaseModel):
    """發送詢問郵件的請求模型"""

    year: int
    redirect_url: str
    type: InquiryType
    audit_session_ids: list[UUID]


class AccessCodeInput(BaseModel):
    """驗證存取碼的請求模型"""

    code: str


class AuditSessionRecommendationSchema(BaseModel):
    year: int | None = None
    authority_name: str
    security_level: str | None = None
    property_name: str
    is_exists: bool = False
    authority_id: UUID


class AuditSessionsImportResult(BaseModel):
    """Audit sessions import result schema."""

    imported_count: int = Field(description="成功匯入的稽核場次數量")
    total_rows: int = Field(description="XLSX 檔案中的總行數（不含表頭）")
    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )
