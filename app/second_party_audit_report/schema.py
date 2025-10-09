from datetime import date, datetime, timezone
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class GetSecondPartyAuditReportInput(BaseModel):
    """取得第二方稽核報告請求輸入模型"""

    id: UUID  # 報告 ID


class HasuraGetSecondPartyAuditReportReq(HasuraActionMixin):
    """取得第二方稽核報告管理請求模型"""

    input: GetSecondPartyAuditReportInput


class GetCiDomainTypeOutput(BaseModel):
    """取得 CI Domain Type 輸出模型"""

    id: UUID
    name: str


class AuditAuthorityOutput(BaseModel):
    """稽核機關輸出模型"""

    id: UUID
    name: str


class GetSecondPartyAuditReportOutput(BaseModel):
    """取得第二方稽核報告輸出模型"""

    id: UUID
    authority_name: str
    central_name: str | None = None
    highter_name: str | None = None
    type_name: str
    year: int
    is_second_party_audit: bool
    ci_domain_type: list[GetCiDomainTypeOutput] | None = None
    audit_report_management_date: date | None = None
    audit_authority: list[AuditAuthorityOutput] | None = None  # 稽核機關列表
    audit_not_conducted_reason: str | None = None  # 未辦理稽核原因
    file_path: str | None = None  # 檔案路徑
    file_name: str | None = None  # 檔案名稱
    fill_status: bool | None = None  # 填報狀態


class GetSecondPartyAuditReportResponse(BaseModel):
    """取得第二方稽核報告回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: GetSecondPartyAuditReportOutput | None = None


# === 稽核詳細資料統一編輯 Schema ===
class AuditedOrgData(BaseModel):
    """受稽核非公務機關資料模型"""

    authority_id: UUID
    authority_name: str
    audit_start_date: date | None = None
    audit_end_date: date | None = None
    improvement_completed: bool = False
    info_security_duty_level: str | None = None
    managed_identity: str | None = None


class ImprovementItemData(BaseModel):
    """改善事項彙整資料模型"""

    authority_id: UUID
    audit_dimension: str = ""
    improvement_items: str = ""
    audit_code: str = ""
    corrective_action: str = ""
    estimated_completion_date: date | None = None
    order_num: int = 1


class AuditDimensionData(BaseModel):
    """稽核構面內容資料模型"""

    audit_dimension: str = ""
    audit_content: str = ""
    order_num: int = 1


class ImprovementScheduleData(BaseModel):
    """改善期程規劃資料模型"""

    authority_id: UUID
    authority_name: str
    improvement_completed: bool = False
    item_count: int = 0
    item_target_year: int | None = None
    item_target_month: int | None = None


class ReportMainData(BaseModel):
    """稽核報告主表資料模型"""

    legal_articles: str | None = None  # 法源依據
    audit_method: str | None = None  # 稽核方式
    total_nonpublic_org_count: int | None = None  # 所管非公務機關總數
    annual_target_audit_count: int | None = None  # 當年度預計稽核數
    expected_full_coverage_year: int | None = None  # 預計完成全部稽核的年份
    onsite_audit_session_count: int | None = None  # 實地稽核場次計數
    paper_review_reason: str | None = None  # 書面審查原因
    paper_review_session_count: int | None = None  # 書審場次
    audit_selection_principle: str | None = None  # 稽核選定原則
    phone_number: str | None = None  # 使用者電話
    name: str | None = None  # 使用者姓名
    email: str | None = None  # 使用者信箱
    updated_at: datetime | None = None  # 送出時間


class UpdateAuditDetailsInput(BaseModel):
    """統一更新稽核詳細資料輸入模型"""

    report_id: UUID

    # 報告主表資料
    report_data: ReportMainData | None = None

    # 子表資料
    audited_orgs: list[AuditedOrgData] = []  # 受稽核非公務機關
    improvement_items: list[ImprovementItemData] = []  # 改善事項彙整
    audit_dimensions: list[AuditDimensionData] = []  # 稽核構面內容
    improvement_schedules: list[ImprovementScheduleData] = []  # 改善期程規劃

    # 提交狀態：true=送出，false=草稿
    is_submit: bool = False

    # 保持向後相容性，新增別名欄位
    nonpublic_orgs: list[AuditedOrgData] = []
    improvement_summaries: list[ImprovementItemData] = []
    audit_contents: list[AuditDimensionData] = []


class HasuraUpdateSubtablesReq(HasuraActionMixin):
    """統一更新稽核詳細資料請求模型"""

    input: UpdateAuditDetailsInput


class UpdateSubtablesResponse(BaseModel):
    """統一更新稽核詳細資料回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    updated_counts: dict[str, int] = {}


class UpdateOnsiteAuditFileContentInput(BaseModel):
    """更新實地稽核檔案內容輸入模型"""

    file_id: UUID = Field(..., description="實地稽核檔案 ID")
    content: str = Field(..., description="檔案內容")


class OnsiteAuditFileOutput(BaseModel):
    """實地稽核檔案輸出模型"""

    id: UUID
    title: str
    fname: str
    fpath: str
    order_num: int
    content: str | None = None


class HasuraUpdateOnsiteAuditFileContentReq(HasuraActionMixin):
    """更新實地稽核檔案內容Hasura請求模型"""

    input: UpdateOnsiteAuditFileContentInput


class UpdateOnsiteAuditFileContentResponse(BaseModel):
    """更新實地稽核檔案內容回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: OnsiteAuditFileOutput | None = None


class SoftDeleteOnsiteAuditFileInput(BaseModel):
    """軟刪除實地稽核檔案輸入模型"""

    file_id: UUID = Field(..., description="實地稽核檔案 ID")


class HasuraDeleteOnsiteAuditFileReq(HasuraActionMixin):
    """軟刪除實地稽核檔案 Hasura 請求模型"""

    input: SoftDeleteOnsiteAuditFileInput


class DeleteOnsiteAuditFileResponse(BaseModel):
    """軟刪除實地稽核檔案回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: OnsiteAuditFileOutput | None = None


# === 取得稽核詳細資料 Schema ===
class GetAllAuditDetailsInput(BaseModel):
    """取得稽核詳細資料輸入模型"""

    management_id: str = Field(..., description="管理 ID")


class HasuraGetAllAuditDetailsReq(HasuraActionMixin):
    """取得稽核詳細資料 Hasura 請求模型"""

    input: GetAllAuditDetailsInput


class GetAllAuditDetailsData(BaseModel):
    """取得稽核詳細資料數據模型"""

    report_main_data: ReportMainData | None = Field(
        default=None, description="報告主表資料"
    )
    audited_organizations: list = Field(
        default_factory=list, description="受稽核機關列表"
    )
    improvement_items: list = Field(default_factory=list, description="改善事項列表")
    audit_dimensions: list = Field(default_factory=list, description="稽核構面列表")
    improvement_schedules: list = Field(
        default_factory=list, description="改善期程列表"
    )
    onsite_audit_files: list = Field(
        default_factory=list, description="實地稽核檔案列表"
    )


class GetAllAuditDetailsResponse(BaseModel):
    """取得稽核詳細資料回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: GetAllAuditDetailsData
