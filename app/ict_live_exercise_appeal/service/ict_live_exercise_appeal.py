"""
Pre Audit Prepare Mail information
"""

import logging
import math
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import ICT_LIVE_EXERCISE_APPEAL_DIR, MEDIA_DIR
from app.helper.generate.file import save_document
from app.helper.graphql.client import get_gql_client
from app.utils.schema import UploadFileData

from ..schema import (
    GetIctLiveExerciseAppealData,
    IctLiveExerciseAppeal,
    IctLiveExerciseAppealAttachmentData,
    IctLiveExerciseAppealBrowsingData,
    IctLiveExerciseAppealData,
    IctLiveExerciseAppealEditingData,
)

logger = logging.getLogger(__name__)
security = HTTPBearer()

APPLICANT_RESULT_IS_OTHER = 2


def normalize_value(value):
    """None -> None；字串 strip；純空白 -> None；其他型別原樣回傳"""
    if value is None:
        return None
    if isinstance(value, str):
        s = value.strip()
        return s if s else None
    return value


def is_missing(v) -> bool:
    """用於驗證：None 或 空白字串都視為缺值"""
    if v is None:
        return True
    if isinstance(v, str) and v.strip() == "":
        return True
    return False


def validate_required_if_completed(
    is_completed: bool, data: dict, required_fields: list[str]
) -> None:
    """is_completed=True 才檢查必填；空白也當缺值"""
    if not is_completed:
        return
    missing = [f for f in required_fields if is_missing(data.get(f))]
    if missing:
        raise HTTPException(
            status_code=400, detail=f"送出失敗：缺少必填欄位 {', '.join(missing)}"
        )


async def set_ict_live_exercise_appeal_service(
    applicant_agency: str,
    is_completed: bool,
    authority_id: UUID,
    application_date: date | None = None,
    applicant_name: str | None = None,
    applicant_phone: str | None = None,
    application_number: str | None = None,
    attack_reference_code: str | None = None,
    attack_summary: str | None = None,
    appeal_reason: str | None = None,
    proof_description: str | None = None,
    files: list[UploadFile] | None = None,
    id: UUID | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> None:
    """
    新增或修改資通系統實兵演練申訴書

    Args:
        application_date: date,
            申訴日期
        applicant_agency: str,
            申訴機關
        applicant_name: str,
            申訴人
        applicant_phone: str,
            申訴人電話
        application_number: str,
            申訴編號 NICS開頭 ex: NICS-INT-2024-000065
        attack_reference_code: str,
            申訴相關攻擊紀錄編號
        attack_summary: str,
            申訴相關攻擊紀錄摘要
        appeal_reason: str,
            申訴理由
        proof_description: str,
            佐證資料
        is_completed: bool,
            是否送出
        files: list[UploadFile] | None = None,
            附件
        id: UUID | None = None,
            申訴書 id
    Returns:
        statusCode 201 Created and return None
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    try:
        REQUIRED_STR_FIELDS = [
            "applicant_name",
            "applicant_phone",
            "application_number",
            "attack_reference_code",
            "attack_summary",
            "appeal_reason",
            "proof_description",
        ]
        REQUIRED_ON_SUBMIT = REQUIRED_STR_FIELDS + [
            "application_date"
        ]  # 送出時也要有日期

        # 在 service 裡組好 dict
        upserting_ict_live_exercise_appeal = {
            "applicant_agency": applicant_agency,
            "application_date": application_date,
            "applicant_name": applicant_name,
            "applicant_phone": applicant_phone,
            "application_number": application_number,
            "attack_reference_code": attack_reference_code,
            "attack_summary": attack_summary,
            "appeal_reason": appeal_reason,
            "proof_description": proof_description,
            "authority_id": authority_id,
            "status": 0,
            "fill_status": False,
        }

        if is_completed:  # 送出
            upserting_ict_live_exercise_appeal["status"] = 1  # 審核中
            upserting_ict_live_exercise_appeal["fill_status"] = True  # 已送出
            # 檢查
            validate_required_if_completed(
                is_completed, upserting_ict_live_exercise_appeal, REQUIRED_ON_SUBMIT
            )
        else:
            for k, v in upserting_ict_live_exercise_appeal.items():
                normalized = normalize_value(v)
                if k in REQUIRED_STR_FIELDS:
                    upserting_ict_live_exercise_appeal[k] = (
                        normalized if normalized is not None else ""
                    )
                else:
                    upserting_ict_live_exercise_appeal[k] = normalized

        if id:  # 更新流程
            upserting_ict_live_exercise_appeal["id"] = id

            result = await get_ict_live_exercise_appeal_by_id_service(id)

            if result.get("fill_status"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail="禁止重複送出"
                )

        ict_live_exercise_appeal_id = await upsert_ict_live_exercise_appeal_service(
            upserting_ict_live_exercise_appeal
        )

        # 有帶上傳的檔案才需要上傳
        if files:
            await upload_attachments_service(
                ict_live_exercise_appeal_id=ict_live_exercise_appeal_id,
                files=files,
                credentials=credentials,
            )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"新增或修改資通系統實兵演練申訴書發生問題: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"新增或修改資通系統實兵演練申訴書發生問題: {str(e)}")
            error_text = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"新增或修改資通系統實兵演練申訴書遇到問題: {error_text}",
        )


async def upsert_ict_live_exercise_appeal_service(
    upserting_ict_live_exercise_appeal: IctLiveExerciseAppeal,
) -> UUID:
    """
    新增 或 更新資通系統實兵演練申訴書，成功則回傳申訴書 id
    新增 -> IctLiveExerciseAppeal 不用帶 id
    更新 -> IctLiveExerciseAppeal 一定得帶 id
    """
    # 新增或更新
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/upsert_ict_live_exercise_appeal.gql",
            {"objects": [upserting_ict_live_exercise_appeal]},
        )

    ict_live_exercise_appeals = check_resp.get("insert_ict_live_exercise_appeal").get(
        "returning", []
    )

    if not ict_live_exercise_appeals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="新增或更新資通系統實兵演練申訴書失敗",
        )

    return ict_live_exercise_appeals[0].get("id")


async def get_ict_live_exercise_appeal_editing_page_by_ict_live_exercise_appeal_id_service(
    ict_live_exercise_appeal_id: UUID,
) -> IctLiveExerciseAppealEditingData:
    """資通系統實兵演練申訴書編輯畫面"""
    # 檢查稽核場次是否存在
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/get_ict_live_exercise_appeal_with_editing_page.gql",
            {"ict_live_exercise_appeal_id": ict_live_exercise_appeal_id},
        )

    ict_live_exercise_appeals = check_resp.get("ict_live_exercise_appeal")

    if not ict_live_exercise_appeals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="資通系統實兵演練申訴書不存在"
        )

    return ict_live_exercise_appeals[0]


async def get_ict_live_exercise_appeal_by_id_service(
    id: UUID,
) -> IctLiveExerciseAppealData:
    """取得 ict_live_exercise_appeal by id"""
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/get_ict_live_exercise_appeal_by_id.gql",
            {"id": str(id)},
        )

    ict_live_exercise_appeals = check_resp.get("ict_live_exercise_appeal")
    if not ict_live_exercise_appeals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"資通系統實兵演練申訴書不存在: {id}",
        )

    return ict_live_exercise_appeals[0]


async def upload_attachments_service(
    ict_live_exercise_appeal_id: UUID,
    files: list[UploadFile],
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> list[UploadFileData]:
    """資通系統實兵演練申訴書的附件"""
    result = await get_ict_live_exercise_appeal_by_id_service(
        ict_live_exercise_appeal_id
    )

    timestamp = int(datetime.now(timezone.utc).timestamp())
    base_path = Path(ICT_LIVE_EXERCISE_APPEAL_DIR)
    base_path.mkdir(parents=True, exist_ok=True)

    saved_attachments = []

    for file in files:
        fname = f"{timestamp}_{file.filename}"
        file_path = Path(base_path, fname)

        try:
            await save_document(file_path, file)

            uploading_attachment = {
                "ict_live_exercise_appeal_id": str(ict_live_exercise_appeal_id),
                "fname": fname,
                "fpath": file_path.relative_to(MEDIA_DIR).as_posix(),
            }
            async with get_gql_client() as c:
                check_resp = await c.execute(
                    "app/ict_live_exercise_appeal/gql/insert_ict_live_exercise_appeal_attachment.gql",
                    {"object": uploading_attachment},
                )
            attachment = check_resp.get(
                "insert_ict_live_exercise_appeal_attachments_one"
            )

            if not attachment:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to record file information for {file.filename}",
                )

            saved_attachments.append(attachment)

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error uploading attachment {file.filename}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload attachment {file.filename}: {str(e)}",
            )

    return saved_attachments


async def get_ict_live_exercise_appeals_service(
    application_date_from: date | None = None,
    application_date_to: date | None = None,
    status: int | None = None,
    applicant_agency: str | None = None,
    higher_agency: str | None = None,
    central_agency: str | None = None,
    authority_type: str | None = None,
    property_name: str | None = None,
    security_level: str | None = None,
    sort_order: str = "desc",
    sort_by: str = "application_date",
    page: int = 1,
    page_num: int = 10,
) -> GetIctLiveExerciseAppealData:
    """
    資通系統實兵演練申訴書 和 資通系統實兵演練審核的列表
    args:
        sort_order
            desc
            asc
        sort_by
            application_date -> 申訴日期
            applicant_agency -> 申訴機關
            applicant_name -> 申訴聯絡人
            applicant_phone -> 聯絡電話
            application_number -> 申訴相關警訊編號
            status -> 審核結果
    """
    search_query = {"is_deleted": {"_eq": False}}
    authority_query = {}

    if higher_agency:
        authority_query.update({"highter_name": {"_eq": higher_agency}})
    if central_agency:
        authority_query.update({"central_name": {"_eq": central_agency}})
    if authority_type:
        authority_query.update({"type_name": {"_eq": authority_type}})
    if property_name:
        authority_query.update({"property_name": {"_eq": property_name}})
    if security_level:
        authority_query.update({"security_level": {"_eq": security_level}})
    if authority_query:
        search_query.update({"authority": authority_query})
    if applicant_agency:
        search_query.update({"applicant_agency": {"_eq": applicant_agency}})
    if application_date_from and application_date_to:
        search_query.update(
            {
                "application_date": {
                    "_gte": application_date_from,
                    "_lte": application_date_to,
                }
            }
        )
    if status:
        search_query.update({"status": {"_eq": status}})

    # 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/get_ict_live_exercise_appeals_with_page.gql",
            {
                "where": search_query,
                "limit": page_num,
                "offset": (page - 1) * page_num,
                "order_by": [{sort_by: sort_order}],
            },
        )
    count = resp["ict_live_exercise_appeal_aggregate"]

    ict_live_exercise_appeals = resp.get("ict_live_exercise_appeal")

    # 回傳結構要符合 GetIctLiveExerciseAppealData
    return {
        "page": page,
        "page_total": math.ceil(count["aggregate"]["count"] / page_num),
        "ict_live_exercise_appeals": ict_live_exercise_appeals,
    }


async def get_ict_live_exercise_appeal_review_by_ict_live_exercise_appeal_id_service(
    ict_live_exercise_appeal_id: UUID,
) -> IctLiveExerciseAppealBrowsingData:
    """資通系統實兵演練申訴書 > 瀏覽 和 資通系統實兵演練審核 > 審核 or 瀏覽"""
    # 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/get_ict_live_exercise_appeal_with_review_or_browse_page.gql",
            {"ict_live_exercise_appeal_id": ict_live_exercise_appeal_id},
        )
    ict_live_exercise_appeals = resp.get("ict_live_exercise_appeal")

    if not ict_live_exercise_appeals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="資通系統實兵演練申訴書不存在"
        )

    ict_live_exercise_appeal = ict_live_exercise_appeals[0]

    # 回傳結構要符合 AuditProcessManagementTaskActionResponse
    return ict_live_exercise_appeal


async def update_ict_live_exercise_appeal(
    id: UUID, creating_ict_live_exercise_appeal: dict
) -> UUID:
    """更新資通系統實兵演練審核書"""
    # 新增或更新
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/update_ict_live_exercise_appeal_by_id.gql",
            {"id": id, "set": creating_ict_live_exercise_appeal},
        )
    updated_ict_live_exercise_appeal = check_resp.get(
        "update_ict_live_exercise_appeal_by_pk"
    )

    if not updated_ict_live_exercise_appeal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="資通系統實兵演練審核書不存在，更新失敗",
        )

    return updated_ict_live_exercise_appeal


async def upsert_ict_live_exercise_appeal_review(
    ict_live_exercise_appeal_id: UUID,
    ict_live_exercise_appeal_review_id: UUID,
    applicant_result: int,  # 申訴結果: 0: 申訴通過,撤銷此筆攻擊紀錄、1: 申訴不通過,維持此筆攻擊紀錄、2: 其他
    applicant_result_other: str,  # 申訴結果選擇其他時，須在此欄位補充描述
    audit_date: date,  # 審核日期
    applicant_result_comment: str,  # 申訴結果說明
) -> IctLiveExerciseAppealBrowsingData:
    """
    新增或更新資通系統實兵演練審核 record
    新增 -> 要把新建立的 ict_live_exercise_appeal_review_id, 更新 ict_live_exercise_appeal.ict_live_exercise_appeal_review_id
    更新 -> 一定要帶 ict_live_exercise_appeal_review_id
    """
    upserting_ict_live_exercise_appeal_review = {
        "applicant_result": applicant_result,
        "audit_date": audit_date,
        "applicant_result_comment": applicant_result_comment,
    }
    upserting_ict_live_exercise_appeal = {"status": 2 if applicant_result == 0 else 3}

    if ict_live_exercise_appeal_review_id:
        upserting_ict_live_exercise_appeal_review.update(
            {"id": ict_live_exercise_appeal_review_id}
        )
    if applicant_result == APPLICANT_RESULT_IS_OTHER and applicant_result_other:
        upserting_ict_live_exercise_appeal_review.update(
            {"applicant_result_other": applicant_result_other}
        )
        upserting_ict_live_exercise_appeal.update({"status": 4})

    # 新增或更新審核狀態
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/upsert_ict_live_exercise_appeal_review.gql",
            {"objects": [upserting_ict_live_exercise_appeal_review]},
        )

    ict_live_exercise_appeal_reviews = check_resp.get(
        "insert_ict_live_exercise_appeal_review"
    ).get("returning", [])

    if not ict_live_exercise_appeal_reviews:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="新增或更新資通系統實兵演練申訴書失敗",
        )

    ict_live_exercise_appeal_review = ict_live_exercise_appeal_reviews[0]

    # 更新 ict_live_exercise_appeal
    upserting_ict_live_exercise_appeal.update(
        {
            "ict_live_exercise_appeal_review_id": ict_live_exercise_appeal_review.get(
                "id"
            )
        }
    )
    updated_ict_live_exercise_appeal = await update_ict_live_exercise_appeal(
        ict_live_exercise_appeal_id,
        upserting_ict_live_exercise_appeal,
    )

    return updated_ict_live_exercise_appeal


async def set_ict_live_exercise_appeal_review_service(
    ict_live_exercise_appeal_id: UUID,
    ict_live_exercise_appeal_review_id: UUID,
    applicant_result: int,  # 申訴結果: 0: 申訴通過,撤銷此筆攻擊紀錄、1: 申訴不通過,維持此筆攻擊紀錄、2: 其他
    applicant_result_other: str,  # 申訴結果選擇其他時，須在此欄位補充描述
    audit_date: date,  # 審核日期
    applicant_result_comment: str,  # 申訴結果說明
) -> IctLiveExerciseAppealBrowsingData:
    """審核資通系統實兵演練申訴書"""
    updated_result = await upsert_ict_live_exercise_appeal_review(
        ict_live_exercise_appeal_id=ict_live_exercise_appeal_id,
        ict_live_exercise_appeal_review_id=ict_live_exercise_appeal_review_id,
        applicant_result=applicant_result,  # 申訴結果: 0: 申訴通過,撤銷此筆攻擊紀錄、1: 申訴不通過,維持此筆攻擊紀錄、2: 其他
        applicant_result_other=applicant_result_other,  # 申訴結果選擇其他時，須在此欄位補充描述
        audit_date=audit_date,  # 審核日期
        applicant_result_comment=applicant_result_comment,  # 申訴結果說明
    )

    return updated_result


async def get_ict_live_exercise_appeal_attachment_by_id_service(
    ict_live_exercise_appeal_attachment_id: UUID,
) -> IctLiveExerciseAppealAttachmentData:
    """取得資通系統實兵演練申訴書附件 by id"""
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/ict_live_exercise_appeal/gql/get_ict_live_exercise_appeal_attachment_by_id.gql",
            {"id": str(ict_live_exercise_appeal_attachment_id)},
        )

    ict_live_exercise_appeal_attachments = check_resp.get(
        "ict_live_exercise_appeal_attachments"
    )
    if not ict_live_exercise_appeal_attachments:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"資通系統實兵演練申訴書附件不存在: {ict_live_exercise_appeal_attachment_id}",
        )

    return ict_live_exercise_appeal_attachments[0]
