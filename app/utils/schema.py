from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class UploadFileData(BaseModel):
    """上傳檔案的回傳結構"""

    fname: str
    fpath: str


class UserRole(StrEnum):
    admin = "admin"
    authority = "authority"
    higher_authority = "higher_authority"
    central_authority = "central_authority"
    next_committee = "next_committee"
    next_observer = "next_observer"
    next_committee_visitor = "next_committee_visitor"
    audit_session_other_worker = "audit_session_other_worker"


class Page(StrEnum):
    pre_audit_notificaitons = "pre_audit_notificaitons"


class MailScheduleJobType(StrEnum):
    """
    受稽機關稽催信: audit_session_notifications
    資安現況簡報稽催信: cyber_security_status_report
    行前通知委員稽催信: pre_audit_committee
    行前通知觀察員稽催信: pre_audit_observer
    行前通知觀摩人員稽催信: pre_audit_committee_visitor
    稽核管考稽催信: audit_control_reminder
    稽核管考審查稽催信: audit_control_review_reminder
    第二方稽核報告填報稽催信: second_party_report_reminder
    社交工程演練填報稽催信: social_engineering_drill_reminder
    網路攻防演練填報稽催信: network_attack_drill_reminder
    """

    audit_session_notifications = "audit_session_notifications"
    cyber_security_status_report = "cyber_security_status_report"
    pre_audit_committee = "pre_audit_committee"
    pre_audit_observer = "pre_audit_observer"
    pre_audit_committee_visitor = "pre_audit_committee_visitor"
    audit_control_reminder = "audit_control_reminder"
    audit_control_review_reminder = "audit_control_review_reminder"
    second_party_report_reminder = "second_party_report_reminder"
    social_engineering_drill_reminder = "social_engineering_drill_reminder"
    network_attack_drill_reminder = "network_attack_drill_reminder"


class MailScheduleJob(BaseModel):
    """稽催信 job結構"""

    id: UUID
    date: date
    status: str
    type: str
    payload: dict
    audit_session_id: UUID


class ConsumeJobResponse(BaseModel):
    """
    稽催信需要先整理再看是否要彙整成一封
    因此每一個 consume_job的 function 都需要回傳此陣列結構

    每一個 consume 都會去撈信件的樣板和要置換的參數

    信件內容必須在 consume_job的 function內呼叫 email_sender的 function 去置換參數
    """

    id: UUID
    email: str
    topic: str
    content: str
    attachments: list[str]


class CreatingMailScheduleJob(BaseModel):
    """新增稽催信 job結構"""

    date: date
    status: str
    type: str
    payload: dict
    audit_session_id: UUID


class ReviewType(StrEnum):
    competent_authority = "competent_authority"
    higher_authority = "higher_authority"


class AuditFormType(StrEnum):
    technical_inspection = "technical_inspection"
    onsite_audit = "onsite_audit"


class UserdimensionData(BaseModel):
    dimension_name: str
    dimension_id: UUID


class AuthorityTypeData(BaseModel):
    authority_name: str
    authority_type: UUID
    highter_name: str
    highter_authority_id: UUID | None = None  # 上級機關id
    central_name: str
    central_authority_id: UUID | None = None  # 中央機關id
    email: str


class AuditSessionDimensionData(BaseModel):
    dimension_name: str
    dimension_id: UUID


class DocumentDimensionData(BaseModel):
    dimension_name: str
    dimension_id: UUID


class AuditSessionAuthoirtyData(BaseModel):
    authority_type: str
    authority_is_industry: bool
    authority_is_tech: bool


class DocumentIdData(BaseModel):
    document_id: UUID


class DocumentTypeData(BaseModel):
    document_type: str
    document_type_id: UUID


class AuditSessionYearData(BaseModel):
    year: int
    on_site_audit_date: date


class AuditSessionData(BaseModel):
    on_site_audit_date: date
    authority_name: str
    auditor_email: str


class AuditSessionMailData(BaseModel):
    id: UUID
    over_date: date
    attachments: list[str]


class AuditSessionNextCommitteeIdData(BaseModel):
    audit_session_next_committee_id: UUID


class AuditSessionNextObserverIdData(BaseModel):
    audit_session_next_observer_id: UUID


class AuditSessionNextObservationIdData(BaseModel):
    audit_session_next_observation_id: UUID


class AuditSessionIsSelectedUserData(BaseModel):
    committee_users: int


class OnsiteAuditDocumentEntry(BaseModel):
    id: UUID
    editor_id: UUID
    content_category: str
    content: str
    note: str
    document_item_id: UUID
    document_type: str


class OnsiteAuditDocumentEntries(BaseModel):
    onsite_audit_document_entries: list[OnsiteAuditDocumentEntry] = Field(
        default_factory=list
    )


class AuthorityData(BaseModel):
    id: UUID
    authority_name: str
    authority_id: UUID
    highter_name: str
    central_name: str
    email: str


class UserData(BaseModel):
    id: UUID
    username: str
    nickname: str
    email: str
    phone_number: str = Field(
        default="",
        description="聯絡電話",
    )
    authority_id: UUID | None = None


class DimensionData(BaseModel):
    id: UUID
    name: str


class Participant(BaseModel):
    id: UUID
    name: str
    email: str
    dimension: DimensionData | None = None


class ChecklistEntry(BaseModel):
    id: UUID
    checklist_reason: str
    checklist_record: list[str]
    checklist_result: int


class ChecklistItem(BaseModel):
    id: UUID
    content: str
    checklist_entries: list[ChecklistEntry] | None = None


class ChecklistTopic(BaseModel):
    checklist_items: list[ChecklistItem]
    order: int
    title: str
    id: UUID


class ChecklistDocument(BaseModel):
    id: UUID
    checklist_topics: list[ChecklistTopic]


class AuditAuthoritySurveyStatus(BaseModel):
    authority_name: str  # 受稽機關名稱
    location: str  # 辦公地點
    department: str  # 辦公單位
    computer_numbers: int  # 使用者電腦數量
    core_system_name: str  # 核心資通系統名稱
    admin_access_core_system_location: str  # 系統管理員存取核心資通系統地點
    domain_server_location: str  # 網域主機放地點寫
    admin_domain_server_access_location: str  # 網域主機管理者存取網域主機地點


class AuditSessionDocumentData(BaseModel):
    id: UUID
    dimension_name: str
    file_type: str
    checklist_documents: ChecklistDocument | None = None
    audit_authority_survey_statuses: list[AuditAuthoritySurveyStatus]


class NextObserverData(BaseModel):
    id: UUID
    name: str
    email: str


class NextCommitteeData(BaseModel):
    id: UUID
    name: str
    email: str
    dimension_name: str
    authority_id: UUID | None = None


class AuditSessionOtherWorker(BaseModel):
    id: UUID
    name: str
    email: str


class EffectiveUser(BaseModel):
    id: UUID
    name: str
    email: str
    on_site_audit_date: date
    authority_name: str
