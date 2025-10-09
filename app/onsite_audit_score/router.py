import json
import logging
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_current_year
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .onsite_audit_score import (
    get_feedback_forms_page_service,
    get_onsite_audit_score_audit_sessions_page_service,
    get_onsite_audit_score_page_service,
    revise_onsite_audit_score_page_data_service,
    upsert_onsite_audit_score_page_data_service,
)
from .resources import validate_and_import_onsite_audit_score_xlsx
from .schema import (
    GetAuditSessionsResponse,
    GetOnsiteAuditScoreDataResponse,
    GetOnsiteAuditScoreFeedbackDataResponse,
    HasuraGetAuditSessionsPageReq,
    HasuraGetOnsiteAuditScoreArgsReq,
    HasuraGetOnsiteAuditScoreFeedbackArgsReq,
    HasuraReviseOnsiteAuditScoreArgsReq,
    HasuraUpdateOnsiteAuditScoreArgsReq,
    OnsiteAuditScoreImportResult,
    ReviseOnsiteAuditScoreDataResponse,
    UpdateOnsiteAuditScoreDataResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer()


@router.get(
    "",
    name="onsite audit score:get audit sessions",
    response_model=GetAuditSessionsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_onsite_audit_score_audit_sessions_page_data(
    req: HasuraGetAuditSessionsPageReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditSessionsResponse:
    """
    Action事件，當用戶進到 稽核發現及通知、觀察員稽核文件填報 及 觀摩人員稽核發現及填報，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可以填寫稽核發現的場次。
    2. 根據 `authority_name, central_name, higher_name`，查詢 get_onsite_audit_score_audit_sessions_page_service
    3. 回傳包含符合規則的稽核場次。
    Args:
        req (HasuraGetAuditSessionsPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditSessionsResponse: 包含audit_sessions資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取稽核場次失敗，將返回 500 狀態碼。
    """
    try:
        limit = req.input.limit
        offset = req.input.offset
        authority_name = req.input.authority_name
        higher_name = req.input.higher_name
        central_name = req.input.central_name
        sort_order = req.input.sort_order
        sort_by = req.input.sort_by
        page_type = req.input.page_type
        keyword = req.input.keyword

        result = await get_onsite_audit_score_audit_sessions_page_service(
            limit=limit,
            offset=offset,
            sort_order=sort_order,
            sort_by=sort_by,
            authority_name=authority_name,
            higher_name=higher_name,
            central_name=central_name,
            credentials=credentials,
            page_type=page_type,
            keyword=keyword,
        )

        return GetAuditSessionsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取稽核發現場次資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"處理稽核發現場次資料時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"處理稽核發現場次資料時發生錯誤: {str(e)}"
            logger.error(error_text)
        return GetAuditSessionsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/filling",
    name="onsite audit score:get page data",
    response_model=GetOnsiteAuditScoreDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_onsite_audit_score_page_data(
    req: HasuraGetOnsiteAuditScoreArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetOnsiteAuditScoreDataResponse:
    """
    Action事件，當用戶進到稽核發現及評分頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要三筆稽核發現表(技檢或實地稽核)、評分表以及observer_score的資料。
    2. 根據 `audit_session_id`及`user_id`，查詢 get_onsite_audit_score_entries_by_audit_session_id。
    3. 根據 `audit_session_id`及`user_id`，查詢 get_onsite_audit_document_entries_by_audit_session_id_by_user_id
    4. 根據 `audit_session_id`，查詢該場次的所有評分員list_all_observer_score_by_audit_session_id。
    4. 根據 `audit_session_id`、`user_id`及`user_role`查詢 get_observer_score_by_audit_session_id_and_committee_id。
    5. 回傳包含 評分表(onsite_audit_score_sheet)、查檢表(checklist)及觀察員評分表(observer_score)。
    Args:
        req (HasuraGetOnsiteAuditScoreArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetOnsiteAuditScoreDataResponse: 包含audit_session_id、onsite_audit_score、onsite_audit_document及observer_score資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取稽核發現及評分資料失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到相關的稽核發現及評分資料，將返回 404 狀態碼。
    """
    try:
        audit_session_id = str(req.input.audit_session_id)
        page_type = req.input.page_type
        queried_user_id = req.input.queried_user_id
        page_data = await get_onsite_audit_score_page_service(
            audit_session_id, page_type, queried_user_id, credentials
        )
        if not page_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到相關的稽核發現及評分資料",
            )
        return GetOnsiteAuditScoreDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取稽核發現及評分資料成功",
            timestamp=datetime.now(timezone.utc),
            data=page_data,
        )
    except HTTPException as http_exc:
        logger.warning(f"查詢失敗: {http_exc.detail}")
        return GetOnsiteAuditScoreDataResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.error(f"處理稽核發現及評分資料時發生錯誤: {e}")
        return GetOnsiteAuditScoreDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理稽核發現及評分資料失敗: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/submit",
    name="onsite audit score:submit page data",
    response_model=UpdateOnsiteAuditScoreDataResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upsert_onsite_audit_score_page_data(
    req: HasuraUpdateOnsiteAuditScoreArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UpdateOnsiteAuditScoreDataResponse:
    """
    Action事件，當用戶填寫完稽核發現及評分頁面，前端打Webhook給Hasura拿更新db資料。
    1. 該頁面需要更新三筆 onsite_audit_score_entry、onsite_audit_document_entry以及observer_score的資料。
    2. 根據 `onsite_audit_score_entries`，更新 upsert_onsite_audit_score_entries.gql。
    3. 根據 `onsite_audit_document_entries`，更新 update_onsite_audit_document_entries.gql。
    4. 根據 `observer_score`，更新upsert_observer_scores.gql。
    5. 根據 `is_completed`來決定要不要更新`audit_sessions.auditors_review_opinion_fill_status`(判斷是否所有參加者都已送出)。
    6. 回傳包含 評分表(onsite_audit_score_sheet)、查檢表(checklist)及觀察員評分表(observer_score)。
    Args:
        req (HasuraUpdateOnsiteAuditScoreArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        UpdateOnsiteAuditScoreDataResponse: 包含onsite_audit_score、onsite_audit_document及observer_score更新成功與否。
    Raises:
        HTTPException: 如果處理過程中發生更新稽核發現及評分資料失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到更新相關的稽核發現及評分資料，將返回 404 狀態碼。
    """
    try:
        audit_session_id = req.input.audit_session_id
        onsite_audit_score_entries = req.input.onsite_audit_score_entries
        onsite_audit_document_entries = req.input.onsite_audit_document_entries
        observer_score = req.input.observer_score
        is_completed = req.input.is_completed
        page_type = req.input.page_type

        update_data_resp = await upsert_onsite_audit_score_page_data_service(
            audit_session_id=audit_session_id,
            is_completed=is_completed,
            onsite_audit_score_entries=onsite_audit_score_entries,
            onsite_audit_document_entries=onsite_audit_document_entries,
            observer_score=observer_score,
            credentials=credentials,
            page_type=page_type,
        )
        if not update_data_resp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到更新相關的稽核發現及評分資料",
            )
        return UpdateOnsiteAuditScoreDataResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="更新稽核發現及評分資料成功",
            timestamp=datetime.now(timezone.utc),
            data=update_data_resp,
        )
    except Exception as e:
        logger.error(f"處理稽核發現及評分資料時發生錯誤: {e}")
        return UpdateOnsiteAuditScoreDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="處理稽核發現及評分資料時發生錯誤: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/revise",
    name="onsite audit score: revise content",
    response_model=ReviseOnsiteAuditScoreDataResponse,
    status_code=status.HTTP_201_CREATED,
)
async def revise_onsite_audit_score_page_data(
    req: HasuraReviseOnsiteAuditScoreArgsReq,
    _: dict = Depends(verify_hasura_token),
    # credentials: HTTPAuthorizationCredentials = Depends(security),
) -> ReviseOnsiteAuditScoreDataResponse:
    """
    Action事件，當用戶填寫完稽核發現及評分頁面，前端打Webhook給Hasura拿更新db資料。
    1. 前端帶入 content，後端會將 content 丟給 ai潤稿，並將潤稿後的結果丟給 revised_content
    Args:
        req (HasuraUpdateOnsiteAuditScoreArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        ReviseOnsiteAuditScoreDataResponse: content, revised_content
    Raises:
        HTTPException: 如果處理過程中發生更新稽核發現及評分資料失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到更新相關的稽核發現及評分資料，將返回 404 狀態碼。
    """
    try:
        content = req.input.content

        logger.info(f"開始潤稿處理，原始內容長度: {len(content)} 字元")

        revised_content = await revise_onsite_audit_score_page_data_service(
            content=content,
        )

        logger.info(
            f"潤稿服務回應類型: {type(revised_content)}, 內容: {revised_content}"
        )

        # 確保 revised_content 是字符串格式
        if not isinstance(revised_content, str):
            logger.warning(f"潤稿回應不是字符串格式: {type(revised_content)}")
            revised_content = str(revised_content)

        # 嘗試解析 JSON，如果失敗則使用原始回應
        try:
            parsed_revised_content = json.loads(revised_content)
            logger.info("潤稿結果成功解析為 JSON 格式")
        except (json.JSONDecodeError, TypeError) as json_err:
            logger.warning(f"潤稿回應無法解析為 JSON: {json_err}，使用原始文字回應")
            parsed_revised_content = revised_content

        return ReviseOnsiteAuditScoreDataResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="潤稿稽核發現及評分資料成功",
            timestamp=datetime.now(timezone.utc),
            data={
                "content": content,
                "revised_content": parsed_revised_content,
            },
        )
    except HTTPException as http_exc:
        logger.warning(f"潤稿處理失敗: {http_exc.detail}")
        return ReviseOnsiteAuditScoreDataResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.error(f"處理潤稿稽核發現及評分資料時發生錯誤: {e}")
        return ReviseOnsiteAuditScoreDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理潤稿稽核發現及評分資料時發生錯誤: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/feedback",
    name="onsite audit score:get observer and vistor page data",
    response_model=GetOnsiteAuditScoreFeedbackDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_onsite_audit_score_feedback_data(
    req: HasuraGetOnsiteAuditScoreFeedbackArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetOnsiteAuditScoreFeedbackDataResponse:
    """
    Action事件，當 觀察員或觀摩人員 進到稽核發現及評分頁面的心得回饋表，前端打Webhook給Hasura拿取頁面資料。
    1. 前端帶入 audit_session_id、page_type、queried_user_id，後端會依身份回傳將該場次的觀察員及觀摩人員的心得回饋表資料(若為admin則回傳該場次所有填寫者的資料)。
    2. 根據 `audit_session_id`及`user_id`，查詢 get_feedback_forms_by_audit_session_id_editor_id_and_editor_type
    3. 回傳包含 該填寫者資訊(queried_user_id)、心得回饋表(feedback_forms)及該場次所有填寫者資料(queried_users)。
    Args:
        req (HasuraGetOnsiteAuditScoreFeedbackArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetOnsiteAuditScoreFeedbackDataResponse: 包含audit_session_id、queried_user_id、queried_users及feedback_forms資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取心得回饋表失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到相關的心得回饋表資料，將返回 404 狀態碼。
    """
    try:
        audit_session_id = str(req.input.audit_session_id)
        page_type = req.input.page_type
        queried_user_id = req.input.queried_user_id
        page_data = await get_feedback_forms_page_service(
            audit_session_id, page_type, queried_user_id, credentials
        )
        if not page_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到相關的心得回饋表資料",
            )
        return GetOnsiteAuditScoreFeedbackDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取心得回饋表資料成功",
            timestamp=datetime.now(timezone.utc),
            data=page_data,
        )
    except HTTPException as http_exc:
        logger.warning(f"查詢失敗: {http_exc.detail}")
        return GetOnsiteAuditScoreFeedbackDataResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.error(f"處理心得回饋表資料時發生錯誤: {e}")
        return GetOnsiteAuditScoreFeedbackDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="處理心得回饋表資料失敗: {e}",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/export",
    name="onsite audit score: export",
)
async def export_onsite_audit_score(
    keyword: str = None,
    year: int = None,
    file_type: FileType = FileType.xlsx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """稽核文件管理-匯出實地稽核評分表"""
    # check perm
    user = await check_user_perm(["audit-doc-management-all-all"], credentials)
    current_year = get_current_year()
    if not year:
        year = current_year
    search_query = {
        "doc_mgmt": {"year": {"_eq": year}},
        "is_deleted": {"_eq": False},
    }

    if keyword:
        search_query.update({"name": {"_iregex": keyword}})

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/onsite_audit_score/gql/get_onsite_audit_score_list.gql",
            {"where": search_query},
        )
        data = resp["onsite_audit_score_sheet"]
    # write excel
    table_title = [
        "文件名稱",
        "類型",
    ]

    table_data = [
        [
            d["name"],
            d["phrase"]["name"],
        ]
        for d in data
    ]
    byte_file = generate_file_with_table(
        file_type,
        "實地稽核評分表列表搜尋結果",
        table_title,
        table_data,
        username=user.username,
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"實地稽核評分表列表搜尋結果{file_type}")
        )
    }
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_CHECKLIST_EXPORT,
    )
    return StreamingResponse(byte_file, headers=headers)


@router.post(
    "/import",
    name="onsite audit score: import checklist from XLSX",
    # response_model=UserImportResult,
)
async def import_onsite_audit_score_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    稽核文件管理-匯入實地稽核評分表

    從 XLSX 檔案匯入實地稽核評分表

    將 XLSX 檔案中的實地稽核評分表資料匯入資料庫，並回傳匯入結果


    Returns:
        匯入結果，包含成功匯入的實地稽核評分表數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # 驗證權限
    user = await check_user_perm(["audit-doc-management-all-all"], credentials)

    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        try:
            contents = await file.read()
            result = await validate_and_import_onsite_audit_score_xlsx(contents)
        except Exception as e:

            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
                extra_text=f"讀取 Excel 檔案失敗：{str(e)}",
            )
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        await insert_logs_to_db(user.id, user.username, LogCode.AUDIT_CHECKLIST_IMPORT)
        if result["error_rows"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=OnsiteAuditScoreImportResult(
                    error_rows=result["error_rows"],
                ).model_dump(),
            )
        return OnsiteAuditScoreImportResult(
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
            extra_text="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
    except HTTPException:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
        )
        raise
    except Exception as e:
        logging.error(f"Error importing next committees from XLSX: {e}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
            extra_text=f"錯誤訊息: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )
