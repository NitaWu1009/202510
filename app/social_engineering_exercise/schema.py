from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.generate.schema import FileType


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str  # 系統訊息代碼
    timestamp: datetime


class CreateSocialEngineeringExercisesManagementResponse(BaseModel):
    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class CreateSocialEngineeringExerciseManagement(BaseModel):
    authorities_id: list[UUID]
    fill_start_date: date
    fill_end_date: date
    fill_count: int


class HasuraCreateSocialEngineeringExerciseManagementsReq(BaseModel):
    input: CreateSocialEngineeringExerciseManagement


class GetSocialEngineeringExercisesReq(BaseModel):
    social_engineering_exercise_management_id: UUID


class HasuraGetSocialEngineeringExercisesReq(BaseModel):
    input: GetSocialEngineeringExercisesReq


class User(BaseModel):
    id: UUID
    username: str
    nickname: str
    email: str
    phone_number: str | None = None


class SocialEngineeringExercise(BaseModel):
    id: UUID
    social_engineering_exercise_management_id: UUID
    exercise_overview: str | None = None
    social_engineering_exercise_start_date: date | None = None
    social_engineering_exercise_end_date: date | None = None
    exercise_criteria: bool | None = None
    group_a_count: int | None = None
    group_b_count: int | None = None
    group_c_count: int | None = None
    group_d_count: int | None = None
    exercise_review: str | None = None
    exercise_additional_suggestion: str | None = None
    fill_status: bool
    exercise_attachment_description: str | None = None
    social_engineering_exercise_attachments: list[dict] | None = None
    editor_id: UUID | None = None
    editor_type: str | None = None
    updated_at: datetime
    user: User


class GetSocialEngineeringExercisesResponse(GenericResponse):
    data: list[SocialEngineeringExercise]


class CreateSocialEngineeeringExerciseManagementData(BaseModel):
    social_engineering_year: int
    authority_id: UUID
    authority_type: str
    authority_name: str
    expected_fill_count: int
    fill_start_date: date
    fill_end_date: date


class SocialEngineeringExerciseFillCountAchieved(BaseModel):
    """社交工程演練填寫數量達成情況"""

    actual_fill_count: int
    expected_fill_count: int
    is_fill_count_achieved: bool


class DeleteSocialEngineeringExercisesResponse(GenericResponse):
    """刪除社交工程演練回應結構"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class DeleteSocialEngineeringExercisesReq(BaseModel):
    id: UUID


class HasuraDeleteSocialEngineeringExercisesReq(BaseModel):
    input: DeleteSocialEngineeringExercisesReq


class SocialEngineeringExerciseManagementImport(BaseModel):
    """社交工程演練管理匯入結果 schema."""

    imported_count: int = Field(description="成功匯入的社交工程演練管理數量")
    total_rows: int = Field(description="XLSX 檔案中的總行數（不含表頭）")
    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )


class SocialEngineeringExerciseManagementImportResponse(GenericResponse):
    data: SocialEngineeringExerciseManagementImport | None = None


class ValidateUUID(BaseModel):
    """驗證 UUID 的 Pydantic 模型"""

    id: UUID


class SocialEngineeringExerciseManagementExportRequest(BaseModel):
    """social engineering exercise management export request schema."""

    keyword: str | None = Field(default=None, description="關鍵字")
    year: int | None = Field(default=None, description="年度")
    authority_name: str | None = Field(default=None, description="機關名稱")
    authority_type: str | None = Field(default=None, description="機關別")
    is_fully_completed: bool | None = Field(default=None, description="本年度填報標準")
    file_type: FileType = Field(default=FileType.xlsx, description="輸出檔案格式")


class GetSocialEngineeringExercisePageReq(BaseModel):
    """social engineering exercise management export request schema."""

    limit: int
    offset: int
    sort_by: str | None = Field(default="created_at", description="排序欄位")
    sort_order: str | None = Field(
        default="desc", description="排序方式，'asc' 或 'desc'"
    )
    authority_name: str | None = None
    authority_type: str | None = None
    higher_name: str | None = None
    central_name: str | None = None
    property_name: str | None = None
    security_level: str | None = None
    roc_year: int | None = None
    keyword: str | None = None
    is_fully_completed: bool | None = None


class HasuraGetSocialEngineeringExercisePageReq(BaseModel):

    input: GetSocialEngineeringExercisePageReq


class SocialEngineeringExerciseManagement(BaseModel):
    """社交工程演練管理資料 schema."""

    id: UUID
    social_engineering_year: int  # 社交工程年度
    authority_id: UUID  # 機關id
    authority_type: str  # 機關類別 ex公務機關 或 特定非公務機關
    authority_name: str  # 機關名稱
    send_mail_at: datetime | None = None  # 寄信時間
    last_filled_date: date | None = None  # 最後填寫日期
    expected_fill_count: int  # 應填次數
    actual_fill_count: int  # 已填次數
    is_fully_completed: bool  # 本年度已達填報標準
    fill_start_date: date  # 開始可填寫的日期
    fill_end_date: date  # 結束可填寫的日期
    is_deleted: bool  # 是否已刪除


class SocialEngineeringExerciseManagementResponse(BaseModel):
    """社交工程演練管理資料回應 schema."""

    page: int  # 當前頁碼
    page_total: int  # 每頁顯示數量
    social_engineering_exercise_managements: list[
        SocialEngineeringExerciseManagement
    ]  # 社交工程演練管理列表


class GetSocialEngineeringExerciseManagementsResponse(GenericResponse):
    data: SocialEngineeringExerciseManagementResponse | None = None
