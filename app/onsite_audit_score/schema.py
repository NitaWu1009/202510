from datetime import datetime
from enum import StrEnum
from typing import Union
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class OnsiteAuditScoreImportResult(BaseModel):
    """Onsite Audit Score import result schema."""

    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime


class OnsiteAuditScorePageType(StrEnum):
    committee = "committee"
    observer = "observer"
    observation = "observation"


class GetOnsiteAuditScorePayload(BaseModel):
    """Action事件，當用戶進到稽核發現及評分頁面，前端打Webhook給Hasura拿取頁面資料。"""

    audit_session_id: UUID
    page_type: OnsiteAuditScorePageType
    queried_user_id: UUID | None = None


class HasuraGetOnsiteAuditScoreArgsReq(HasuraActionMixin):
    input: GetOnsiteAuditScorePayload


class OnsiteAuditScoreCommitteeResponse(BaseModel):
    """稽核評分表頁面資訊"""

    audit_session_id: UUID
    onsite_audit_score: list
    onsite_audit_document: list
    technical_inspection: list | None = None
    observer_score: list | None = None
    unscored_next_observers: list | None = None
    is_completed: bool | None = None
    queried_user_id: UUID
    queried_users: list[dict]
    queried_user: dict


class OnsiteAuditScoreAdminResponse(BaseModel):
    """稽核評分表頁面資訊"""

    audit_session_id: UUID
    onsite_audit_score: list
    onsite_audit_document: list
    technical_inspection: list | None = None
    observer_score: list | None = None
    unscored_next_observers: list | None = None
    is_completed: bool
    queried_user_id: UUID
    queried_users: list[dict]
    queried_user: dict


class OnsiteAuditScoreObserverAndObservationResponse(BaseModel):
    """稽核評分表頁面資訊"""

    audit_session_id: UUID
    onsite_audit_score: list
    onsite_audit_document: list
    technical_inspection: list | None = None
    is_completed: bool
    queried_user_id: UUID
    queried_users: list[dict]
    queried_user: dict


class GetOnsiteAuditScoreDataResponse(GenericResponse):
    """列出該 受稽機關通知 > 填寫 相關資料次"""

    data: (
        Union[
            OnsiteAuditScoreCommitteeResponse,
            OnsiteAuditScoreObserverAndObservationResponse,
            OnsiteAuditScoreAdminResponse,
        ]
        | None
    ) = None


class updateOnsiteAuditScorePayload(BaseModel):
    """稽核評分表頁面更新請求"""

    audit_session_id: UUID
    onsite_audit_score_entries: list
    onsite_audit_document_entries: list
    observer_score: dict | None = None
    is_completed: bool
    page_type: str


class HasuraUpdateOnsiteAuditScoreArgsReq(HasuraActionMixin):
    input: updateOnsiteAuditScorePayload


class OnsiteAuditScoreCommitteeListResponse(BaseModel):
    """稽核評分表是否更新成功的回應"""

    onsite_audit_score: bool
    onsite_audit_document: bool
    observer_score: bool


class OnsiteAuditScoreObserverAndObservationListResponse(BaseModel):
    """稽核評分表是否更新成功的回應"""

    onsite_audit_score: bool
    onsite_audit_document: bool


class UpdateOnsiteAuditScoreDataResponse(GenericResponse):
    """列出該 受稽機關通知 > 填寫 相關資料次"""

    data: Union[
        OnsiteAuditScoreCommitteeListResponse,
        OnsiteAuditScoreObserverAndObservationListResponse,
    ]


class OnsiteAuditScoreFillStatusCount(BaseModel):
    """稽核評分表是否更新成功的回應"""

    completed_committee_count: int


class ReviseOnsiteAuditScorePayload(BaseModel):
    """稽核評分表頁面更新請求"""

    content: str


class HasuraReviseOnsiteAuditScoreArgsReq(HasuraActionMixin):
    input: ReviseOnsiteAuditScorePayload


class ReviseOnsiteAuditScoreData(BaseModel):
    """潤稿的回傳結構"""

    content: str
    revised_content: dict


class ReviseOnsiteAuditScoreDataResponse(GenericResponse):
    """action 潤稿的回傳結構"""

    data: ReviseOnsiteAuditScoreData | None = None


class AuditSessionsPageInput(BaseModel):
    limit: int
    offset: int
    sort_by: str | None = Field(default="on_site_audit_date", description="排序欄位")
    sort_order: str | None = Field(
        default="desc", description="排序方式，'asc' 或 'desc'"
    )
    page_type: str
    authority_name: str | None = None
    higher_name: str | None = None
    central_name: str | None = None
    keyword: str | None = None


class HasuraGetAuditSessionsPageReq(HasuraActionMixin):
    input: AuditSessionsPageInput


class AuditSessionsData(BaseModel):
    audit_sessions: list
    page: int
    page_total: int


class GetAuditSessionsResponse(GenericResponse):
    """列出符合的稽核場次資料"""

    data: AuditSessionsData | None = None


class GetOnsiteAuditScoreFeedbackPayload(BaseModel):
    """Action事件，當用戶進到稽核發現及評分頁面的心得回饋表，前端打Webhook給Hasura拿取頁面資料。"""

    audit_session_id: UUID
    page_type: OnsiteAuditScorePageType
    queried_user_id: UUID | None = None


class HasuraGetOnsiteAuditScoreFeedbackArgsReq(HasuraActionMixin):
    input: GetOnsiteAuditScoreFeedbackPayload


class FeedbackForm(BaseModel):
    """心得回饋表的單一表單結構"""

    id: UUID
    audit_session_id: UUID
    audit_flow_advice: str | None = None
    experience_help: str | None = None
    other_advice: str | None = None
    editor_id: UUID | None = None


class GetOnsiteAuditScoreFeedbackData(BaseModel):
    """心得回饋表頁面資訊"""

    audit_session_id: UUID
    feedback_forms: list[FeedbackForm] | None = None
    queried_user_id: UUID | None = None
    queried_users: list[dict] | None = None


class GetOnsiteAuditScoreFeedbackDataResponse(GenericResponse):
    """列出該 受稽機關通知 > 填寫 相關資料次"""

    data: GetOnsiteAuditScoreFeedbackData | None = None
