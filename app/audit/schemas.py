from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class AuditOrderItem(StrEnum):
    audit_category_name = "audit_category_name"
    search_count = "search_count"
    name = "name"
    is_active = "is_active"
    audit_logs_count = "audit_logs_count"
    id = "id"


class AuditsContentUnit(BaseModel):
    code: str | None
    level: str
    name: str
    order: int
    parent_id: UUID | None
    id: UUID
    audit_logs_id: UUID


class AuditsDoc(BaseModel):
    audits_name: str
    category_name: str
    init_content: str
    template: str
    is_active: bool
    content_unit: list[AuditsContentUnit]


class AuditLogs(BaseModel):
    count: int
    ids: list[UUID]


class AuditSchema(BaseModel):
    audit_category_id: UUID
    audit_category_name: str
    search_count: int = 0
    is_active: bool
    name: str
    id: UUID
    init_content: str
    template: str
    audit_logs: AuditLogs
    audit_log_lastest_id: UUID
    audit_logs_count: int


class SearchAuditResp(BaseModel):
    page_total: int
    page: int
    data: list[AuditSchema]
