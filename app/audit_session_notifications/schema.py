from datetime import date, datetime
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str  # 系統訊息代碼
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


class AuditSessionBase(BaseModel):
    """稽核場次基本資訊"""

    id: UUID | None = None
    on_site_audit_date: date | None = None
    is_industry_control: bool = False
    is_tech_inspection: bool = False
    notify_status: bool = False
    authority: AuthorityBase
    auditor: AuditorBase
    phrase: PhraseBase


class SendMailInput(BaseModel):
    """儲存且寄信受稽機關通知信的請求模型"""

    audit_session_id: UUID
    topic: str
    content: str
    attachment_paths: list[Path]


class HasuraSendMailArgsReq(HasuraActionMixin):
    input: SendMailInput


class AuditSessionMailResponse(BaseModel):
    """更新受稽機關通知信的回傳結構"""

    id: UUID
    audit_session_id: UUID
    topic: str
    content: str
    authority_email: str
    notify_status: bool


class AuditSessionInDB(AuditSessionBase):
    """從資料庫返回的稽核場次模型"""

    id: UUID
    on_site_audit_date: date
    is_industry_control: bool
    is_tech_inspection: bool
    notify_status: bool
    authority: AuthorityBase
    auditor: AuditorBase
    phrase: PhraseBase


class AuditSessionNotificationResponse(AuditSessionInDB):
    """返回給客戶端的受稽機關通知模型"""


class AuditSessionNotificationsPage(BaseModel):
    """受稽機關通知分頁列表模型"""

    items: list[AuditSessionNotificationResponse]
    total: int
    page: int
    size: int
    pages: int


class createauditdoc(BaseModel):
    audit_session_id: UUID | None = None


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


class CreateAuditSessionMailRequest(BaseModel):
    """新增受稽機關通知"""

    audit_session_id: UUID


class AuditSessionNotificationsDetailInput(BaseModel):
    """受稽機關通知詳細資料請求模型"""

    audit_session_id: UUID = Field(default=None, description="稽核場次ID，UUID格式")


class HasuraGetAuditSessionNotificationsDetailPageReq(HasuraActionMixin):
    """請求受稽機關通知"""

    input: AuditSessionNotificationsDetailInput


class AuditSessionNotificationDetailResponse(BaseModel):
    """檢查回傳audit session notification的資料格式"""

    audit_session_id: UUID = Field(default=None, description="稽核場次ID")
    audit_session_agencies: list[dict] = Field(
        default_factory=list, description="受稽機關聯絡人資料"
    )
    audit_session_documents: list[dict] = Field(
        default_factory=list, description="受稽機關通知相關文件資料"
    )


class GetAuditSessionNotificationDetailDataResponse(GenericResponse):
    """列出該 受稽機關通知 > 填寫 相關資料次"""

    data: AuditSessionNotificationDetailResponse | None = None


class AuditSessionNotificationDocumentDetailInput(BaseModel):
    """請求受稽機關通知 > 文件填寫頁面資料請求模型"""

    audit_session_document_id: UUID = Field(
        default=None, description="受稽機關通知文件ID，UUID格式"
    )


class HasuraGetAuditSessionNotificationDocumentDetailPageReq(HasuraActionMixin):
    """請求受稽機關通知 > 文件填寫頁面資料"""

    input: AuditSessionNotificationDocumentDetailInput


class AuditSessionNotificationDocumentDetailResponse(BaseModel):
    """檢查回傳audit session notification document的資料格式"""

    audit_session_id: UUID = Field(default=None, description="稽核機關通知文件ID")
    checklist: list[dict] = Field(
        default_factory=list, description="受稽機關通知查檢表資料"
    )
    file_type: str = Field(default=None, description="稽核機關通知文件類型")
    audit_authority_survey_status: list[dict] = Field(
        default_factory=list, description="受稽機關現況調查表"
    )
    fill_status: bool = Field(default=False, description="是否填寫完成")


class GetAuditSessionNotificationDocumentDetailDataResponse(GenericResponse):
    """列出該 受稽機關通知 > 受稽機關填寫 > 文件填寫 相關資料次"""

    data: AuditSessionNotificationDocumentDetailResponse | None = None


class AuditSessionNotificationDocumentEntriesInput(BaseModel):
    """更新受稽機關通知 > 文件填寫頁面資料"""

    is_completed: bool = Field(default=False, description="是否已完成文件填寫")
    upsert_entries: list[dict] = Field(
        default_factory=list, description="受稽機關通知資料"
    )
    audit_session_document_id: UUID = Field(
        default=None, description="受稽機關通知文件ID，UUID格式"
    )
    user_id: UUID = Field(default=None, description="使用者ID，UUID格式")


class HasuraUpsertAuditSessionNotificationDocumentEntriesReq(HasuraActionMixin):
    """更新受稽機關通知 > 文件填寫頁面資料"""

    input: AuditSessionNotificationDocumentEntriesInput


class AuditSessionNotificationDocumentEntriesResponse(BaseModel):
    """檢查回傳audit session notification document entries的資料格式"""

    is_completed: bool = Field(default=False, description="是否已完成文件填寫")
    upsert_entries_status: bool = Field(
        default=False, description="是否有成功更新受稽機關通知資料"
    )


class UpsertAuditSessionNotificationDocumentEntriesDataResponse(GenericResponse):
    """列出該 受稽機關通知 > 受稽機關填寫 > 文件填寫 相關資料次"""

    data: AuditSessionNotificationDocumentEntriesResponse | None = None


class UpsertAuditSessionNotificationDocumentDetail(BaseModel):
    """受稽機關通知 > 受稽機關填寫更新結果"""

    upsert_entries_status: bool


class UploadFileData(BaseModel):
    """上傳檔案的回傳結構"""

    audit_session_mail_id: UUID
    fname: str
    fpath: str


class AuditSessionNotificationUploadFileData(BaseModel):
    """上傳受稽機關通知檔案的回傳結構"""

    audit_session_document_id: UUID
    fname: str
    fpath: str


class AuditSessionsData(BaseModel):
    audit_sessions: list
    page: int
    page_total: int


class GetAuditSessionsResponse(GenericResponse):
    """列出符合的稽核場次資料"""

    data: AuditSessionsData | None = None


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
    year: int | None = None
    notify_status: bool | None = None
    keyword: str | None = None


class HasuraGetAuditSessionsPageReq(HasuraActionMixin):
    input: AuditSessionsPageInput


class ValidateUUID(BaseModel):
    """驗證 UUID 的 Pydantic 模型"""

    id: UUID


class AuditAuthoritySurveyStatusImportResult(BaseModel):
    """受稽機關現況調查表匯入結果"""

    imported_count: int = Field(description="成功匯入的稽核場次數量")
    total_rows: int = Field(description="XLSX 檔案中的總行數（不含表頭）")
    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )
