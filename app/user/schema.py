from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin

PWD_DUPLICATED_LIMIT = 3


class UserIsActive(BaseModel):
    id: UUID
    is_active: bool


class UserId(BaseModel):
    user_id: UUID


class UpdateUserIsActiveReq(HasuraActionMixin):
    """啟用/禁用使用者"""

    input: UserId


class UserImportResult(BaseModel):
    """User import result schema."""

    imported_count: int = Field(description="成功匯入的使用者數量")
    total_rows: int = Field(description="XLSX 檔案中的總行數（不含表頭）")
    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )
