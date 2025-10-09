from datetime import date
from uuid import UUID

from fastapi import UploadFile
from pydantic import BaseModel

from app.utils.schema import GenericResponse


class IctLiveExerciseAppeal(BaseModel):
    """資通系統實兵演練申訴書"""

    id: UUID | None = None  # 主鍵
    application_date: date  # 申訴日期
    applicant_agency: str  # 申訴機關
    applicant_name: str  # 申訴聯絡人
    applicant_phone: str  # 申訴聯絡人電話
    application_number: str  # 申訴編號 NICS開頭 ex: NICS-INT-2024-000065
    attack_reference_code: str  # 申訴相關攻擊紀錄編號
    attack_summary: str  # 申訴相關攻擊紀錄摘要
    appeal_reason: str  # 申訴理由
    proof_description: str  # 佐證資料
    status: int | None = (
        None  # 狀態 0: 填寫中、1: 審核中、2: 審核完畢(通過)、3: 審核完畢(不通過)
    )
    fill_status: bool  # 是否送出
    files: list[UploadFile] | None = None


class IctLiveExerciseAppealData(BaseModel):
    """資通系統實兵演練審核"""

    id: UUID
    fill_status: bool  # 是否送出


class IctLiveExerciseAppealRecord(BaseModel):
    """資通系統實兵演練審核 or 資通系統實兵演練申訴書單一列的資訊"""

    id: UUID | None = None  # 主鍵
    application_date: date | None = None  # 申訴日期
    applicant_agency: str  # 申訴機關
    applicant_name: str  # 申訴聯絡人
    applicant_phone: str  # 申訴聯絡人電話
    application_number: str  # 申訴編號 NICS開頭 ex: NICS-INT-2024-000065
    status: int | None = (
        None  # 審核結果 0: 填寫中、1: 審核中、2: 審核完畢(通過)、3: 審核完畢(不通過)
    )


class GetIctLiveExerciseAppealData(BaseModel):
    """資通系統實兵演練審核 or 資通系統實兵演練申訴書列表回傳結構"""

    page: int  # 當前頁碼
    page_total: int  # 每頁顯示數量
    ict_live_exercise_appeals: list[IctLiveExerciseAppealRecord]  # 列表資訊


class GetIctLiveExerciseAppealsResponse(GenericResponse):
    """資通系統實兵演練審核 or 資通系統實兵演練申訴書列表 action回傳結構"""

    data: GetIctLiveExerciseAppealData


class IctLiveExerciseAppealReview(BaseModel):
    """資通系統實兵演練審核"""

    id: UUID
    applicant_result: int  # 申訴結果: 0: 申訴通過,撤銷此筆攻擊紀錄、1: 申訴不通過,維持此筆攻擊紀錄、2: 其他
    applicant_result_other: str | None = None  # 申訴結果選擇其他時，須在此欄位補充描述
    audit_date: date  # 審核日期
    applicant_result_comment: str  # 申訴結果說明


class IctLiveExerciseAppealAttachments(BaseModel):
    """資通系統實兵演練申訴書附件"""

    id: UUID  # 主鍵
    ict_live_exercise_appeal_id: UUID  # 資通系統實兵演練申訴書 id
    fpath: str  # 檔案路徑
    fname: str  # 檔名


class IctLiveExerciseAppealBrowsingData(BaseModel):
    """資通系統實兵演練申訴書 + 審核 + 附件"""

    id: UUID | None = None  # 主鍵
    application_date: date  # 申訴日期
    applicant_agency: str  # 申訴機關
    applicant_name: str  # 申訴聯絡人
    applicant_phone: str  # 申訴聯絡人電話
    application_number: str  # 申訴編號 NICS開頭 ex: NICS-INT-2024-000065
    attack_reference_code: str  # 申訴相關攻擊紀錄編號
    attack_summary: str  # 申訴相關攻擊紀錄摘要
    appeal_reason: str  # 申訴理由
    proof_description: str  # 佐證資料
    ict_live_exercise_appeal_review: IctLiveExerciseAppealReview | None = None
    ict_live_exercise_appeal_attachments: list[IctLiveExerciseAppealAttachments]


class BrowseIctLiveExerciseAppealResponse(GenericResponse):
    data: IctLiveExerciseAppealBrowsingData | None = None


class IctLiveExerciseAppealEditingData(BaseModel):
    """資通系統實兵演練申訴書 + 審核 + 附件"""

    id: UUID | None = None  # 主鍵
    application_date: date  # 申訴日期
    applicant_agency: str  # 申訴機關
    applicant_name: str  # 申訴聯絡人
    applicant_phone: str  # 申訴聯絡人電話
    application_number: str  # 申訴編號 NICS開頭 ex: NICS-INT-2024-000065
    attack_reference_code: str  # 申訴相關攻擊紀錄編號
    attack_summary: str  # 申訴相關攻擊紀錄摘要
    appeal_reason: str  # 申訴理由
    proof_description: str  # 佐證資料
    ict_live_exercise_appeal_attachments: IctLiveExerciseAppealAttachments
    fill_status: bool  # 是否送出


class GetIctLiveExerciseAppealEditingResponse(GenericResponse):
    data: IctLiveExerciseAppealEditingData


class IctLiveExerciseAppealAttachmentData(BaseModel):
    """資通系統實兵演練申訴書附件回傳結構"""

    id: UUID  # 主鍵
    ict_live_exercise_appeal_id: UUID  # 資通系統實兵演練申訴書 id
    fpath: str  # 檔案路徑
    fname: str  # 檔名
