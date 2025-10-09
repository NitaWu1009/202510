from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.helper.hasura.schema import HasuraActionMixin


class PostCreateCyberAttackDefenseExerciseManagementInput(BaseModel):
    """建立網路攻擊防禦演練管理請求輸入模型"""

    authorities: list[UUID]
    fill_start_date: date
    fill_end_date: date
    exercise_type: int


class HasuraCreateCyberAttackDefenseExerciseManagementInput(HasuraActionMixin):
    """建立網路攻擊防禦演練管理請求模型"""

    input: PostCreateCyberAttackDefenseExerciseManagementInput


class CreateCyberAttackDefenseExerciseManagementResponse(BaseModel):
    """建立網路攻擊防禦演練管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class PostEditCyberAttackDefenseExerciseManagementInput(BaseModel):
    """編輯網路攻擊防禦演練管理請求輸入模型"""

    id: UUID
    fill_start_date: date
    fill_end_date: date


class HasuraEditCyberAttackDefenseExerciseManagementInput(HasuraActionMixin):
    """編輯網路攻擊防禦演練管理請求模型"""

    input: PostEditCyberAttackDefenseExerciseManagementInput


class EditCyberAttackDefenseExerciseManagementResponse(BaseModel):
    """編輯網路攻擊防禦演練管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class PostDeleteCyberAttackDefenseExerciseManagementInput(BaseModel):
    """刪除網路攻擊防禦演練管理請求輸入模型"""

    id: UUID | None = None
    ids: list[UUID] | None = None

    @model_validator(mode="after")
    def at_least_one_id(self) -> "PostDeleteCyberAttackDefenseExerciseManagementInput":
        if not self.id and not self.ids:
            raise ValueError("請提供 id 或 ids")
        return self


class HasuraDeleteCyberAttackDefenseExerciseManagementInput(HasuraActionMixin):
    """刪除網路攻擊防禦演練管理請求模型"""

    input: PostDeleteCyberAttackDefenseExerciseManagementInput


class DeleteCyberAttackDefenseExerciseManagementResponse(BaseModel):
    """刪除網路攻擊防禦演練管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class CyberAttackDefenseExerciseImportResult(BaseModel):
    """網路攻防演練管理匯入結果模型"""

    imported_count: int
    total_rows: int
    error_rows: list[dict]
