from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class DimensionInfo(BaseModel):
    id: UUID
    name: str


class CommitteeInfo(BaseModel):
    id: UUID
    name: str
    dimension: DimensionInfo


class CommitteeList(BaseModel):
    next_committees: list[CommitteeInfo]


class DimensionItem(BaseModel):
    id: UUID
    code: str
    name: str


class DimensionResult(BaseModel):
    phrases: list[DimensionItem]


class AuditReportGeneratorListItem(BaseModel):
    """稽核報告產製項目模型"""

    id: UUID
    on_site_audit_date: date
    authority_name: str | None = None
    highter_name: str | None = None
    central_name: str | None = None
    auditor_name: str | None = None
    security_level: str | None = None
    property_name: str | None = None
    sub_property_name: str | None = None
    is_industry_control: bool
    is_tech_inspection: bool
    is_report_view: bool


class AuditReportGeneratorItem(BaseModel):
    """稽核報告產製項目模型"""

    audit_session_id: UUID
    audit_form_type: str
    audit_form_category: str
    is_hiding: bool
    is_editable: bool
    order_num: int | None = None
    id: UUID | None = None
    dimension_id: UUID | None = None
    phrase_name: str | None = None
    next_committees_id: UUID | None = None
    name: str | None = None
    content_category: bool | None = None
    content: str | None = None
    note: str | None = None
    corrections_content: str | None = None
    audit_code: str | None = None
    editor_id: UUID | None = None
    editor_name: str | None = None


class PostAuditReportGeneratorItemsInput(BaseModel):
    """稽核報告產製項目列表輸入模型"""

    items: list[AuditReportGeneratorItem]


class HasuraPostAuditReportGeneratorItemsReq(HasuraActionMixin):
    """稽核報告產製項目列表請求模型"""

    input: PostAuditReportGeneratorItemsInput


class GetAuditReportGeneratorItemsBySessionIdInput(BaseModel):
    """根據稽核場次 ID 列出稽核報告產製項目的輸入模型"""

    session_id: UUID


class HasuraGetAuditReportGeneratorItemsBySessionIdReq(HasuraActionMixin):
    """根據稽核場次 ID 列出稽核報告產製項目的請求模型"""

    input: GetAuditReportGeneratorItemsBySessionIdInput


class GetAuditReportGeneratorInput(BaseModel):
    """列出稽核報告產製的輸入模型"""

    page: int = Field(default=1, ge=1, description="頁碼，從 1 開始")
    page_size: int = Field(default=10, ge=1, description="每頁項目數量")
    sort_by: str | None = Field(default=None, description="排序欄位")
    sort_order: str | None = Field(
        default=None, description="排序方式，'asc' 或 'desc'"
    )


class HasuraGetAuditReportGeneratorReq(HasuraActionMixin):
    input: GetAuditReportGeneratorInput


class AuditReportGeneratorItems(BaseModel):
    """稽核報告產製列表數據模型"""

    total: int
    total_pages: int
    current_page: int
    items: list[AuditReportGeneratorListItem]


class AuditReportGeneratorItemsResponse(BaseModel):
    """稽核報告產製列表回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: AuditReportGeneratorItems | None = None


class AuditReportGroupByDimension(BaseModel):
    dimension_name: str
    items: list[AuditReportGeneratorItem]


class GroupedAuditReportGeneratorItems(BaseModel):
    groups: list[AuditReportGroupByDimension]


class AuditReportGroupByDimensionResponse(BaseModel):
    """稽核報告產製列表回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: GroupedAuditReportGeneratorItems | None = None


class CreateAuditReportGeneratorResponse(BaseModel):
    """稽核報告產製回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class SortAuditReportGeneratorResponse(BaseModel):
    """排序稽核報告產製回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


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


class PutAuditReportGeneratorItem(BaseModel):
    """更新稽核報告產製項目模型"""

    id: UUID
    order_num: int | None = None
    audit_code: str | None = None
    is_editable: bool | None = None
    corrections_content: str | None = None
    kick_out: bool | None = None
    is_hiding: bool | None = None


class HasuraPutAuditReportGeneratorItemsReq(HasuraActionMixin):
    """更新稽核報告產製項目請求模型"""

    input: PutAuditReportGeneratorItem


class AuditReportGeneratorIsEditable(BaseModel):
    is_editable: bool
    editor_id: UUID
    editor_name: str
    editor_type: str


class PutAuditReportGeneratorResponse(BaseModel):
    """更新稽核報告產製項目回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: AuditReportGeneratorIsEditable | None = None


class AuditReporterGeneratorItemStatus(BaseModel):
    """稽核報告產製項目狀態模型"""

    id: UUID
    is_editable: bool
    editor_id: UUID | None = None
    editor_type: str | None = None


class AuditCodeFromAiItem(BaseModel):
    """稽核報告產製項目模型"""

    id: UUID
    corrections_content: str


class HasuraInputWrapper(BaseModel):
    items: list[AuditCodeFromAiItem]


class HasuraGetAuditCodeFromAiReq(HasuraActionMixin):
    """從 AI 獲取稽核代碼請求模型"""

    input: HasuraInputWrapper


class AuditReporterGeneratorItemAuditCode(BaseModel):
    id: UUID
    audit_code: str


class GetAuditCodeFromAiResponse(BaseModel):
    """從 AI 獲取稽核代碼回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: list[AuditReporterGeneratorItemAuditCode] | None = None
