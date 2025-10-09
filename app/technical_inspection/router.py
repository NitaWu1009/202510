import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.helper.auth import verify_hasura_token

from .schema import (
    GetAuditSessionsDataResponse,
    GetTechnicalInspectionDataResponse,
    HasuraGetAuditSessionsArgsReq,
    HasuraGetTechnicalInspectionArgsReq,
    HasuraPostTechnicalInspectionArgsReq,
    UpsertTechnicalInspectionListResponse,
)
from .technical_inspection import (
    get_audit_sessions_technical_inspection_page_service,
    get_technical_inspection_page_service,
    upsert_technical_inspection_page_data_service,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "",
    name="technical inspection:get audit sessions",
    response_model=GetAuditSessionsDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_sessions_technical_inspection_page_data(
    req: HasuraGetAuditSessionsArgsReq,
    _: dict = Depends(verify_hasura_token),
) -> GetAuditSessionsDataResponse:
    """
    Action事件，當用戶進到技術檢測頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可以填寫技術檢測的場次。
    2. 根據 `audit_session_id`，查詢 list_all_audit_session_technical_inspection
    3. 回傳包含符合規則的稽核場次。
    Args:
        req (GetAuditSessionsPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditSessionsDataResponse: 包含audit_sessions資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取稽核場次失敗，將返回 500 狀態碼。
    """
    try:
        limit = req.input.limit
        offset = req.input.offset
        keyword = req.input.keyword
        sort_order = req.input.sort_order
        sort_by = req.input.sort_by
        authority_name = req.input.authority_name
        higher_name = req.input.higher_name
        central_name = req.input.central_name

        result = await get_audit_sessions_technical_inspection_page_service(
            limit=limit,
            offset=offset,
            sort_order=sort_order,
            sort_by=sort_by,
            authority_name=authority_name,
            higher_name=higher_name,
            central_name=central_name,
            keyword=keyword,
        )
        return GetAuditSessionsDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取稽核場次資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"處理受稽機關場次列表資料時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"處理受稽機關場次列表資料時發生錯誤: {str(e)}"
            logger.error(error_text)
        return GetAuditSessionsDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/detail",
    name="technical inspection:get technical inspection page data",
    response_model=GetTechnicalInspectionDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_technical_inspection_page_data(
    req: HasuraGetTechnicalInspectionArgsReq,
    _: dict = Depends(verify_hasura_token),
) -> GetTechnicalInspectionDataResponse:
    """
    Action事件，當用戶進到技術檢測填寫頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面顯示技術檢測表項目資料及用戶填寫資料。
    2. 根據 `audit_session_id`，查詢 get_technical_inspection_by_audit_session_id。
    3. 回傳包含 技術檢測填報項目(technical_inspection_category、technical_inspection_entry)、用戶填寫技術檢測發現(technical_inspection_entry)以及技術檢測項目評分(technical_inspection_item_score)的資料。
    Args:
        req (GetTechnicalInspectionPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetTechnicalInspectionDataResponse: 包含audit_session_id、technical_inspection_category資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取技術檢測發現資料失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到相關的技術檢測發現，將返回 404 狀態碼。
    """
    try:
        audit_session_id = str(req.input.audit_session_id)

        page_data = await get_technical_inspection_page_service(
            audit_session_id=audit_session_id
        )
        if not page_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到相關的技術檢測發現資料",
            )
        return GetTechnicalInspectionDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取技術檢測發現資料成功",
            timestamp=datetime.now(timezone.utc),
            data=page_data,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"處理技術檢測發現時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"處理技術檢測發現時發生錯誤: {str(e)}"
            logger.error(error_text)
        return GetTechnicalInspectionDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/submit",
    name="technical inspection:submit page data",
    response_model=UpsertTechnicalInspectionListResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upsert_technical_inspection_page_data(
    req: HasuraPostTechnicalInspectionArgsReq,
    _: dict = Depends(verify_hasura_token),
) -> UpsertTechnicalInspectionListResponse:
    """
    Action事件，當用戶填寫完技術檢查發現頁面，前端打Webhook給Hasura拿更新db資料。
    1. 該頁面需要更新兩筆 technical_inspection_item_score以及technical_inspection_entry的資料。
    2. 根據 `technical_inspection_item_scores`，更新 update_technical_inspection_item_scores.gql。
    3. 根據 `technical_inspection_entries`，更新 update_technical_inspection_entries.gql。
    4. 回傳包含audit_session_id、is_completed(文件是否完成)、technical_inspection_entries及technical_inspection_item_scores更新成功與否。
    Args:
        req (HasuraPostTechnicalInspectionArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        UpsertTechnicalInspectionListResponse: 包含audit_session_id、is_completed(文件是否完成)、technical_inspection_entries及technical_inspection_item_scores更新成功與否。
    Raises:
        HTTPException: 如果處理過程中發生更新技術檢測發現資料失敗，將返回 500 狀態碼。
    """
    try:
        audit_session_id = req.input.audit_session_id
        is_completed = req.input.is_completed
        technical_inspection_entries = req.input.technical_inspection_entries
        technical_inspection_item_scores = req.input.technical_inspection_item_scores

        update_data_resp = await upsert_technical_inspection_page_data_service(
            audit_session_id,
            is_completed,
            technical_inspection_entries,
            technical_inspection_item_scores,
        )
        return UpsertTechnicalInspectionListResponse(
            system_msg_code=status.HTTP_204_NO_CONTENT,
            system_msg="更新技術檢測發現資料成功",
            timestamp=datetime.now(timezone.utc),
            data={
                "technical_inspection_entries": update_data_resp.get(
                    "technical_inspection_entries"
                ),
                "technical_inspection_item_scores": update_data_resp.get(
                    "technical_inspection_item_scores"
                ),
                "is_completed": is_completed,
                "audit_session_id": str(audit_session_id),
            },
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"更新技術檢測發現資料時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"更新技術檢測發現資料時發生錯誤: {str(e)}"
            logger.error(error_text)
        return UpsertTechnicalInspectionListResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )
