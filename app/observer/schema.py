from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl

from app.helper.generate.schema import FileType
from app.helper.hasura.schema import HasuraActionMixin


class AttachmentType(StrEnum):
    PRIVACY_CONSENT = "privacy_consent"
    NDA = "nda"


class SendInquiryMailInput(BaseModel):
    year: int
    redirect_url: HttpUrl = None


class SendSelectionMailInput(BaseModel):
    redirect_url: HttpUrl = None
    next_observer_id: UUID | None = None
    year: int


class ObserverExportRequest(BaseModel):
    """Observer export request schema."""

    keyword: str | None = Field(default=None, description="關鍵字")
    authority_id: UUID | None = Field(default=None, description="機關id")
    begin_year: int | None = Field(default=None, description="起始年度")
    central_oid: str | None = Field(default=None, description="中央目的事業主管機關oid")
    higher_oid: str | None = Field(default=None, description="上級機關oid")
    dimension_id: UUID | None = Field(default=None, description="構面id")
    file_type: FileType = Field(default=FileType.xlsx, description="輸出檔案格式")


class NextObserverExportRequest(BaseModel):
    """Next observer export request schema."""

    keyword: str | None = Field(default=None, description="關鍵字")
    authority_id: UUID | None = Field(default=None, description="機關id")
    year: int | None = Field(default=None, description="年度")
    central_oid: str | None = Field(default=None, description="中央目的事業主管機關oid")
    higher_oid: str | None = Field(default=None, description="上級機關oid")
    dimension_id: UUID | None = Field(default=None, description="構面id")
    file_type: FileType = Field(default=FileType.xlsx, description="輸出檔案格式")


class SeletionNextObserverExportRequest(BaseModel):
    """Selection Next observer export request schema."""

    keyword: str | None = Field(default=None, description="關鍵字")
    authority_id: UUID | None = Field(default=None, description="機關id")
    year: int | None = Field(default=None, description="年度")
    dimension_id: UUID | None = Field(default=None, description="構面id")
    is_selected: bool | None = Field(default=None, description="是否入選")
    file_type: FileType = Field(default=FileType.xlsx, description="輸出檔案格式")


class ObserverImportResult(BaseModel):
    """Observer import result schema."""

    imported_count: int = Field(description="成功匯入的觀察員數量")
    total_rows: int = Field(description="CSV 檔案中的總行數（不含表頭）")
    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )


class NextObserverImportResult(BaseModel):
    """Next Observer import result schema."""

    imported_count: int = Field(description="成功匯入的年度觀察員數量")
    total_rows: int = Field(description="CSV 檔案中的總行數（不含表頭）")
    error_rows: list[dict] = Field(
        default_factory=list, description="匯入失敗的行數與錯誤訊息"
    )


class RecommendationInput(BaseModel):
    """AI觀察員推薦 req"""

    keyword: str | None = None
    ci_domain: list[UUID] | None = None
    dimension_ids: list[UUID] | None = None
    num: int = 5


class HasuraRecommendationReq(HasuraActionMixin):
    input: RecommendationInput
