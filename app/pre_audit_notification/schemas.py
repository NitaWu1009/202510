from datetime import date, datetime
from enum import Enum, StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.generate.schema import FileType
from app.helper.hasura.schema import HasuraActionMixin


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime


class AuthorityBase(BaseModel):
    """機關基本資訊"""

    id: UUID
    authority_name: str
    highter_name: str
    central_name: str
    type_name: str
    security_level: str | None = None
    email: str | None = None
    property_name: str
    sub_property_name: str


class AuditorBase(BaseModel):
    """稽核人員基本資訊"""

    id: UUID
    name: str


class PhraseBase(BaseModel):
    """詞彙基本資訊"""

    name: str
    code: str


class Recipient(BaseModel):
    """收件者資訊模型"""

    id: UUID
    email: str


class RecipientPage(BaseModel):
    audit_session_next_id: UUID
    next_id: UUID
    email: str
    name: str


class SendMailToRecipientsInput(BaseModel):
    """寄信給收件者的請求模型"""

    audit_session_id: UUID
    recipients: list[Recipient]
    other_workers: list[Recipient] | None = None


class HasuraSendMailToRecipientsArgsReq(HasuraActionMixin):
    input: SendMailToRecipientsInput


class SendToPreAuditNotificationRecipientsResponse(GenericResponse):
    """
    通知收件者的信件的回傳結構
    system_msg_code
    system_msg
    timestamp
    data: recipients
    """

    data: list[Recipient] | None = None


class AuditSessionsPageInput(BaseModel):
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


class HasuraGetAuditSessionsPageReq(HasuraActionMixin):
    input: AuditSessionsPageInput


class AuditSessionsData(BaseModel):
    audit_sessions: list
    page: int
    page_total: int


class GetAuditSessionsResponse(GenericResponse):
    """列出符合的稽核場次資料"""

    data: AuditSessionsData | None = None


class RecipientType(str, Enum):
    committee = "committee"
    observer = "observer"
    observation = "observation"


class GetPreNotificationRecipientsInput(BaseModel):
    """列出稽核行前通知通知信收件者的請求模型"""

    audit_session_id: UUID
    type: str


class HasuraGetPreNotificationRecipientsReq(HasuraActionMixin):
    input: GetPreNotificationRecipientsInput


class PreNotificationRecipientsData(BaseModel):
    authority_name: str
    recipients: list[RecipientPage]


class GetPreNotificationRecipientsResponse(GenericResponse):
    """列出稽核行前通知通知信收件者的回傳結構"""

    data: PreNotificationRecipientsData | None = None


class PreNotificationPageType(StrEnum):
    committee = "committee"
    observer = "observer"
    observation = "observation"


class HasuraGetPreNotificationUserFillingInput(BaseModel):
    """列出稽核行前通知通知信收件者的請求模型"""

    audit_session_id: UUID
    page_type: PreNotificationPageType
    queried_user_id: UUID | None = None


class HasuraGetPreNotificationUserFillingReq(HasuraActionMixin):
    input: HasuraGetPreNotificationUserFillingInput


class ChecklistCommitteeReviewOpinon(BaseModel):
    id: UUID
    review_opinion: list[str]


class ChecklistEntry(BaseModel):
    checklist_reason: str
    checklist_record: list[str]
    checklist_result: int
    editor_id: UUID
    editor_type: str
    checklist_committee_review_opinion: ChecklistCommitteeReviewOpinon | None = None


class ChecklistItem(BaseModel):
    content: str
    checklist_entries: list[ChecklistEntry] | None = None


class ChecklistTopic(BaseModel):
    checklist_items: list[ChecklistItem]
    order: int
    title: str


class ChecklistDocument(BaseModel):
    checklist_topics: list[ChecklistTopic]


class AuditSessionDocumentData(BaseModel):
    id: UUID
    checklist_documents: ChecklistDocument


class PreNotificationUserFillingData(BaseModel):
    audit_session_document: dict
    queried_users: list[dict] | None = None
    queried_user: dict | None = None


class GetPreNotificationUserFillingsResponse(GenericResponse):
    """列出稽核行前通知通知信收件者的回傳結構"""

    data: PreNotificationUserFillingData | None = None


class MailData(BaseModel):
    """取得信件的主旨和內文"""

    content: str
    topic: str


class MailToCommitteeTemplateParams(BaseModel):
    audit_date: date
    audit_agency: str
    meeting_address: str
    contact_info: str
    link_member_fill_pre: str
    facets: str


class MailToCommitteeSubjectParams(BaseModel):
    audit_date: date
    audit_agency: str


class MailToCommitteeParams(BaseModel):
    template_params: MailToCommitteeTemplateParams
    subject_params: MailToCommitteeSubjectParams


class MailToObserverTemplateParams(BaseModel):
    audit_date: date
    audit_agency: str
    meeting_address: str
    contact_info: str
    link_observation_fill_pre: str
    link_observer_fill_pre: str
    facets: str


class MailToObserverSubjectParams(BaseModel):
    audit_date: date
    audit_agency: str


class MailToObserverParams(BaseModel):
    template_params: MailToObserverTemplateParams
    subject_params: MailToObserverSubjectParams


class MailToObservationTemplateParams(BaseModel):
    audit_date: date
    audit_agency: str
    meeting_address: str
    contact_info: str
    link_observation_fill_pre: str
    link_observer_fill_pre: str
    facets: str


class MailToObservationSubjectParams(BaseModel):
    audit_date: date
    audit_agency: str


class MailToObservationParams(BaseModel):
    template_params: MailToObservationTemplateParams
    subject_params: MailToObservationSubjectParams


class ChecklistPreAuditNotificationExportRequest(BaseModel):
    """Checklist request schema."""

    file_type: FileType = Field(default=FileType.xlsx, description="輸出檔案格式")
    audit_session_document_id: UUID = Field(
        default=None, description="受稽機關通知文件ID，UUID格式"
    )
    page_type: PreNotificationPageType = Field(
        default=PreNotificationPageType.committee,
        description="頁面類型，預設為 committee",
    )
