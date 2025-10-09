from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class ReviewIctLiveExerciseAppealInput(BaseModel):
    """請求審核資通系統實兵演練申訴書"""

    ict_live_exercise_appeal_id: UUID
    ict_live_exercise_appeal_review_id: UUID | None = None
    applicant_result: int  # 申訴結果: 0: 申訴通過,撤銷此筆攻擊紀錄、1: 申訴不通過,維持此筆攻擊紀錄、2: 其他
    applicant_result_other: str | None = Field(
        default=None, description="其他，補充描述"
    )  # 申訴結果選擇其他時，須在此欄位補充描述
    audit_date: date  # 審核日期
    applicant_result_comment: str  # 申訴結果說明


class HasuraReviewIctLiveExerciseAppealDataReq(HasuraActionMixin):
    """請求審核資通系統實兵演練申訴書 action參數"""

    input: ReviewIctLiveExerciseAppealInput
