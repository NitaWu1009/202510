from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


#   稽核重點產製的pydantic模型
class CreateAuditFocusResponse(BaseModel):
    """建立稽核重點產製的回應模型"""

    generator_id: UUID | None = None


class CreateAuditFocusGenerator(BaseModel):
    """建立稽核重點產製的模型"""

    audit_session_id: UUID
    audit_session_document_id: UUID


class ChecklistEntryInfo(BaseModel):
    """稽核清單項目資訊"""

    checklist_item_id: UUID
    checklist_content: str
    order: int
    audit_focus: str | None = None
    audit_basis: str | None = None
    audit_reference: str | None = None
    audit_evidence: str | None = None
    checklist_result: int | None = None
    checklist_reason: str | None = None
    checklist_record: str | None = None


class TopicChecklistForAI(BaseModel):
    """AI 稽核重點產製的主題清單模型"""

    topic_title: str
    topic_order: int
    checklist_items: list[ChecklistEntryInfo]


class CreateAuditFocusGeneratorItem(BaseModel):
    """建立稽核重點產製項目的模型"""

    generator_id: UUID
    checklist_item_id: UUID
    checklist_content: str | None = None
    ai_check_item: str | None = None
    ai_suggestion: str | None = None
    order: int | None


class AuditFocusGeneratorTopicItem(BaseModel):
    """建立稽核重點產製項目的模型"""

    checklist_content: str | None = None
    ai_check_item: str | None = None
    ai_suggestion: str | None = None
    order: int | None


class AuditFocusGeneratorTopic(BaseModel):
    """稽核重點產製的主題模型"""

    checklist_topic: str | None = None
    item: list[AuditFocusGeneratorTopicItem] | None = None


class AuditFocusGeneratorPayload(BaseModel):
    """稽核重點產製的輸入模型"""

    session_id: UUID


class AuditFocusGeneratorItemsBySessionIdReq(HasuraActionMixin):
    """根據稽核場次 ID 列出稽核重點產製項目的請求模型"""

    input: AuditFocusGeneratorPayload


class GenericResponse(BaseModel):
    """通用回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: list[AuditFocusGeneratorTopic] | None = None
