from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class PostSecondPartyAuditReportsInput(BaseModel):
    """建立第二方稽核報告管理請求輸入模型"""

    authority_ids: list[UUID]
    fill_start_date: date
    fill_end_date: date


class HasuraCreateSecondPartyAuditReportsReq(HasuraActionMixin):
    """建立第二方稽核報告管理請求模型"""

    input: PostSecondPartyAuditReportsInput


class CreateSecondPartyAuditReportsResponse(BaseModel):
    """建立第二方稽核報告管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class PostDeleteSecondPartyAuditReportsInput(BaseModel):
    """刪除第二方稽核報告管理請求輸入模型"""

    id: UUID


class HasuraDeleteSecondPartyAuditReportsReq(HasuraActionMixin):
    """刪除第二方稽核報告管理請求模型"""

    input: PostDeleteSecondPartyAuditReportsInput


class DeleteSecondPartyAuditReportsResponse(BaseModel):
    """刪除第二方稽核報告管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class SecondPartyAuditReportImportResult(BaseModel):
    """第二方稽核報告管理匯入結果模型"""

    imported_count: int
    total_rows: int
    error_rows: list[dict]
