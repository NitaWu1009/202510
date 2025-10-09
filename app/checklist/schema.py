from pydantic import BaseModel, Field


class ChecklistImportResult(BaseModel):
    """Checklist import result schema."""

    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )
