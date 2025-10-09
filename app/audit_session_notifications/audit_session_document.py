"""
Audit Session notification mail Attachment Module

Handles file uploading and downloading for audit session notification mail attachments.
"""

import logging
import math
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import SpooledTemporaryFile
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from openpyxl import load_workbook

from app.core.config import AUDIT_SESSION_NOTIFICATIONS_DIR, MEDIA_DIR
from app.helper.generate.file import (
    convert_docx_to_pdf_odt,
    generate_excel_with_table,
    generate_word_with_table,
    save_document,
)
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.oidc.auth import check_user_perm
from app.oidc.schema import UserSchema
from app.utils.audit_session_service import (
    get_audit_session_authority_type,
    get_audit_session_year,
)
from app.utils.user_service import get_user_by_id

from .schema import (
    AuditSessionNotificationDetailResponse,
    AuditSessionNotificationDocumentDetailResponse,
    AuditSessionNotificationUploadFileData,
    AuditSessionsData,
    UpsertAuditSessionNotificationDocumentDetail,
)

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def create_audit_session_document(
    audit_session_id: UUID,
    on_site_audit_date: str,
) -> bool:
    """建立稽核場次時，順便建立受稽機關現況調查表"""
    # 建立基本受稽機關填寫文件
    # 資通安全維護計劃、資通安全維護計劃實施情形及資安現況簡報
    creating_audit_session_documents = [
        {
            "audit_session_id": str(audit_session_id),
            "file_type": "cyber_security_maintenance_plan",
            "file_type_id": None,
            "dimension_name": None,
        },
        {
            "audit_session_id": str(audit_session_id),
            "file_type": "cyber_security_plan_implementation",
            "file_type_id": None,
            "dimension_name": None,
        },
        {
            "audit_session_id": str(audit_session_id),
            "file_type": "cyber_security_status_report",
            "file_type_id": None,
            "dimension_name": None,
        },
    ]

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_session_notifications/gql/create_audit_session_documents.gql",
            {"objects": creating_audit_session_documents},
        )

    if not resp.get("insert_audit_session_documents"):
        logger.error("Failed to create audit session document")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="建立受稽機關核文件失敗",
        )

    on_site_audit_date = date.fromisoformat(on_site_audit_date)
    authority_type_resp = await get_audit_session_authority_type(audit_session_id)
    # 機關類型 ex. 公務機關及特定非公務機關
    authority_type = authority_type_resp.get("authority_type")
    # 獲取該稽核場次 是否工控
    authority_is_industry = authority_type_resp.get("authority_is_industry")
    authority_is_tech = authority_type_resp.get("authority_is_tech")
    creating_audit_session_documents = []
    if authority_type:
        async with get_gql_client() as c:
            check_resp = await c.execute(
                "app/audit_session_notifications/gql/get_checklist_by_year.gql",
                {
                    "year": str(on_site_audit_date.year),
                    "phrases_name": authority_type,
                    "code": "checklist_category",
                },
            )

        checklist_docs = check_resp.get("checklist")

        if not checklist_docs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="查檢表不存在"
            )

        creating_audit_session_documents = [
            {
                "audit_session_id": str(audit_session_id),
                "file_type": "checklist_management",
                "file_type_id": checklist_docs[0].get("id"),
                "dimension_name": authority_type,
            }
        ]
    # 是否技檢
    if authority_is_tech:
        # 受稽機關現況調查表、技術檢測基本資料調查表、核心資通系統評選表、核心資通系統安全防護評量表、組態設定現況調查表
        creating_audit_session_documents.append(
            {
                "audit_session_id": str(audit_session_id),
                "file_type": "audit_authority_survey_status",
                "file_type_id": None,
                "dimension_name": None,
            }
        )
    if authority_is_industry:
        async with get_gql_client() as c:
            industry_control_checklist_document_resp = await c.execute(
                "app/audit_session_notifications/gql/get_industry_control_checklist_by_year.gql",
                {
                    "year": str(on_site_audit_date.year),
                    "phrases_name": "工控",
                    "code": "checklist_category",
                },
            )

        # 工業控制系統或運營科技資安稽核實地稽核紀錄表
        industry_checklist_docs = industry_control_checklist_document_resp.get(
            "checklist"
        )

        if not industry_checklist_docs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="工控查檢表不存在"
            )
        creating_audit_session_documents.append(
            {
                "audit_session_id": str(audit_session_id),
                "file_type": "checklist_management",
                "file_type_id": industry_checklist_docs[0].get("id"),
                "dimension_name": "工控",
            }
        )

    # 執行 GraphQL 查詢
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_session_notifications/gql/create_audit_session_documents.gql",
            {"objects": creating_audit_session_documents},
        )

    if not resp.get("insert_audit_session_documents"):
        logger.error("Failed to create audit session document")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="建立受稽機關核文件失敗",
        )
    return True if resp.get("insert_audit_session_documents") else False


async def get_audit_session_notification_detail_page_service(
    audit_session_id: UUID,
) -> AuditSessionNotificationDetailResponse:
    """當用戶進入受稽機關通知列表，點選填寫後，拿取受稽機關通知相關資料。
    Args:
        audit_session_id (UUID): 稽核場次ID。
    Returns:
        dict:{
            "audit_session_agencies": 受稽機關通知聯絡人列表。
            "audit_session_documents": 受稽機關通知相關文件。
        }
    """
    resp_data = {}

    async with get_gql_client() as c:
        audit_session_agencies_resp = await c.execute(
            "app/audit_session_notifications/gql/list_audit_agency_contact_by_audit_session_id.gql",
            {"audit_session_id": str(audit_session_id)},
        )

    resp_data["audit_session_agencies"] = audit_session_agencies_resp.get(
        "audit_session_agencies"
    )

    async with get_gql_client() as c:
        audit_session_documents_list_resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_documents_by_audit_session_id.gql",
            {"audit_session_id": str(audit_session_id)},
        )
    audit_session_document_list = []
    for document in audit_session_documents_list_resp.get("audit_session_documents"):
        file_name = ""
        if document.get("file_type") == "audit_authority_survey_status":
            file_name = "受稽機關現況調查表"
        elif document.get("file_type") == "cyber_security_maintenance_plan":
            file_name = "資通安全維護計劃"
        elif document.get("file_type") == "cyber_security_plan_implementation":
            file_name = "資通安全維護計劃實施情形"
        elif document.get("file_type") == "cyber_security_status_report":
            file_name = "資安現況簡報"
        else:
            file_name = document.get("checklist_documents").get("name")
        audit_session_document_list.append(
            {
                "id": document.get("id"),
                "name": file_name,
                "file_status": document.get("fill_status"),
                "editor_id": document.get("editor_id"),
                "file_type": document.get("file_type"),
                "updated_at": document.get("updated_at"),
            }
        )

    resp_data["audit_session_documents"] = audit_session_document_list
    resp_data["audit_session_id"] = audit_session_id

    return resp_data


async def get_audit_session_notification_document_detail_page_service(
    audit_session_document_id: UUID,
) -> AuditSessionNotificationDocumentDetailResponse:
    """當用戶進入受稽機關通知列表，點選填寫後，拿取受稽機關通知相關資料。
    Args:
        audit_session_document_id (UUID): 受稽稽核機關通知文件ID。
    Returns:
        dict:{
            "audit_session_document_id": 受稽稽核機關通知文件ID
            "file_type": 檔案類型
            "checklist": 受稽機關通知相關文件,
            "audit_authority_survey_status": 受稽機關現況調查表
        }
    """
    resp_data = {}

    async with get_gql_client() as c:
        audit_session_document_resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_document_file_type_by_id.gql",
            {"id": str(audit_session_document_id)},
        )
    audit_session_document = audit_session_document_resp.get("audit_session_documents")
    if not audit_session_document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="受稽稽核機關通知文件不存在"
        )
    file_type = audit_session_document[0]["file_type"]
    resp_data["file_type"] = file_type
    if file_type == "checklist_management":
        async with get_gql_client() as c:
            checklist_resp = await c.execute(
                "app/audit_session_notifications/gql/get_audit_checklist_document_detail_by_id.gql",
                {"id": str(audit_session_document_id)},
            )
        resp_data["checklist"] = checklist_resp.get("audit_session_documents")
    elif file_type == "audit_authority_survey_status":
        async with get_gql_client() as c:
            audit_authority_survey_status_list_resp = await c.execute(
                "app/audit_session_notifications/gql/get_audit_authority_survey_status_by_audit_session_document_id.gql",
                {"audit_session_document_id": str(audit_session_document_id)},
            )
        resp_data["audit_authority_survey_status"] = (
            audit_authority_survey_status_list_resp.get("audit_authority_survey_status")
        )
    resp_data["audit_session_document_id"] = audit_session_document_id
    resp_data["fill_status"] = audit_session_document[0]["fill_status"]
    return resp_data


async def upsert_audit_session_notification_document_detail_page_service(
    is_completed: bool,
    user_id: UUID,
    audit_session_document_id: UUID,
    upsert_entries: list[dict],
) -> UpsertAuditSessionNotificationDocumentDetail:
    """當用戶進入受稽機關通知列表，填寫資料後，更新受稽機關通知相關資料。
    Args:
        id(UUID): 受稽稽核機關通知文件ID。
        is_completed(Boolean): 文件是否送出。
        audit_session_document_id(UUID): 受稽機關通知相關文件id。
        upsert_entries(list): 更新的檔案資料。
    Returns:
        dict:{
            "upsert_entries_status": 受稽機關通知相關文件更新狀態。
        }
    """
    resp_data = {}
    async with get_gql_client() as c:
        audit_session_document_resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_document_file_type_by_id.gql",
            {"id": str(audit_session_document_id)},
        )
    file_type = audit_session_document_resp.get("audit_session_documents")[0][
        "file_type"
    ]
    if file_type == "checklist_management":
        upsert_checklist_entries_status = False
        async with get_gql_client() as c:
            checklist_entries_resp = await c.execute(
                "app/audit_session_notifications/gql/upsert_audit_checklist_document_detail.gql",
                {"objects": upsert_entries},
            )

        upsert_checklist_entries_status = (
            checklist_entries_resp
            and "insert_checklist_entry" in checklist_entries_resp
            and checklist_entries_resp["insert_checklist_entry"]["affected_rows"] > 0
        )
        resp_data["upsert_entries_status"] = upsert_checklist_entries_status
    elif file_type == "audit_authority_survey_status":
        upsert_audit_authority_survey_status_status = False
        async with get_gql_client() as c:
            audit_authority_survey_status_entries_resp = await c.execute(
                "app/audit_session_notifications/gql/upsert_audit_authority_survey_status.gql",
                {"objects": upsert_entries},
            )

        upsert_audit_authority_survey_status_status = (
            audit_authority_survey_status_entries_resp
            and "insert_audit_authority_survey_status"
            in audit_authority_survey_status_entries_resp
            and audit_authority_survey_status_entries_resp[
                "insert_audit_authority_survey_status"
            ]["affected_rows"]
            > 0
        )
        resp_data["upsert_entries_status"] = upsert_audit_authority_survey_status_status

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_session_notifications/gql/update_audit_session_document_by_id.gql",
            {
                "id": str(audit_session_document_id),
                "set": {
                    "fill_status": is_completed,
                    "editor_id": str(user_id),
                },
            },
        )
    return resp_data


async def upload_audit_session_notification_attachments(
    audit_session_document_id: UUID,
    files: list[UploadFile],
    id: UUID | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionNotificationUploadFileData:
    """
    上傳受稽機關通知檔案
    ex. 資通安全維護計劃、資通安全維護計劃實施情形及資安現況簡報
    """

    timestamp = int(datetime.now(timezone.utc).timestamp())
    base_path = Path(AUDIT_SESSION_NOTIFICATIONS_DIR)
    base_path.mkdir(parents=True, exist_ok=True)

    saved_attachments = []

    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="僅接受 .pdf 檔案")
        fname = f"{timestamp}_{file.filename}"
        file_path = Path(base_path, fname)
        await save_document(file_path, file)

        try:
            uploading_attachment = {
                "audit_session_document_id": str(audit_session_document_id),
                "fname": fname,
                "fpath": file_path.relative_to(MEDIA_DIR).as_posix(),
            }
            if id:
                uploading_attachment.update({"id": id})
            logger.info(uploading_attachment)
            async with get_gql_client() as c:
                check_resp = await c.execute(
                    "app/audit_session_notifications/gql/upload_audit_session_notification_attachment.gql",
                    {"objects": uploading_attachment},
                )
            attachment = check_resp.get(
                "insert_audit_session_notification_attachments"
            ).get("returning")[0]

            if not attachment:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to record file information for {file.filename}",
                )

            saved_attachments = attachment

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error uploading attachment {file.filename}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload attachment {file.filename}: {str(e)}",
            )

    return saved_attachments


async def get_audit_session_notification_audit_sessions_page_service(
    limit: int,
    offset: int,
    sort_order: str = "desc",
    sort_by: str = "on_site_audit_date",
    authority_name: str | None = None,
    higher_name: str | None = None,
    central_name: str | None = None,
    roc_year: int | None = None,
    notify_status: bool | None = None,
    keyword: str | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionsData:
    """
    列出符合條件的稽核場次
    Args:
        limit (int): 分頁限制數量，最少要帶 1。
        offset (int): 分頁偏移量。
        order_by (str): 排序條件，格式為 "key.direction"。
        authority_name (str | None): 機關名稱過濾條件。
        higher_name (str | None): 上一級機關名稱過濾條件。
        central_name (str | None): 中央機關名稱過濾條件。
    Returns:
        list[dict]: 包含符合條件的稽核場次資料。
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    # 1. 處理查詢條件
    search_query = {"is_deleted": {"_eq": False}}
    authority_query = {}
    if authority_name:
        authority_query.update({"authority_name": {"_eq": authority_name}})
    if higher_name:
        authority_query.update({"highter_name": {"_eq": higher_name}})
    if central_name:
        authority_query.update({"central_name": {"_eq": central_name}})
    if authority_query:
        search_query.update({"authority": authority_query})
    if roc_year:
        year = roc_year + 1911  # 民國轉西元
        start_date = f"{year}-01-01"
        end_date = f"{year + 1}-01-01"
        search_query.update(
            {"on_site_audit_date": {"_gte": start_date, "_lt": end_date}}
        )  # 民國年轉西元年
    if notify_status:
        search_query.update({"notify_status": {"_eq": notify_status}})

    order_by = []
    if sort_by not in [
        "authority_name",
        "highter_name",
        "central_name",
        "property_name",
        "sub_property_name",
        "security_level",
    ]:
        order_by = [{sort_by: sort_order}]
    else:
        order_by = [{"authority": {sort_by: sort_order}}]

    if keyword:
        search_query.update(
            {
                "_or": [
                    {"authority": {"authority_name": {"_ilike": f"%{keyword}%"}}},
                    {"authority": {"property_name": {"_ilike": f"%{keyword}%"}}},
                    {"authority": {"sub_property_name": {"_ilike": f"%{keyword}%"}}},
                ]
            }
        )
    # 2. 取得使用者身份
    user = await check_user_perm(
        ["audit-session-notification-all-all", "audit-session-fill-all-all"],
        credentials,
    )
    if user.is_admin:
        # 全都撈，原本的路
        result = await get_audit_session_notification_audit_sessions_admin_page_service(
            search_query=search_query, limit=limit, offset=offset, order_by=order_by
        )
    else:  # SSO 及 帳號非admin登入
        queried_user = await get_user_by_id(user.id)
        authority_id = queried_user.get("authority_id")
        search_query.update({"authority_id": {"_eq": authority_id}})

        result = await get_audit_session_notification_audit_sessions_sso_page_service(
            search_query=search_query, limit=limit, offset=offset, order_by=order_by
        )

    count = result.get("count")
    audit_sessions = result.get("audit_sessions")

    return {
        "page": offset,
        "page_total": math.ceil(count["aggregate"]["count"] / limit),
        "audit_sessions": audit_sessions,
    }


async def get_audit_session_notification_audit_sessions_admin_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict]
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_notification_admin.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
            },
        )
    audit_sessions = resp.get("audit_sessions", [])
    count = resp.get("audit_sessions_aggregate")
    for audit_session in audit_sessions:
        audit_session["role"] = "admin"

    return {"audit_sessions": audit_sessions, "count": count}


async def get_audit_session_notification_audit_sessions_sso_page_service(
    search_query: dict, limit: int, offset: int, order_by: list[dict]
) -> dict:
    # 3. 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_notification_sso.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
            },
        )
    audit_sessions = resp.get("audit_sessions", [])
    count = resp.get("audit_sessions_aggregate")
    for audit_session in audit_sessions:
        audit_session["role"] = "authority"

    return {"audit_sessions": audit_sessions, "count": count}


async def validate_and_import_audit_authority_survey_status_from_excel(
    audit_session_document_id: UUID, file_bytes: bytes, user: UserSchema
) -> dict:
    """
    驗證並匯入受稽機關現況調查表資料 XLSX 資料

    Args:
        audit_session_document_id (UUID): 受稽機關通知文件ID
        file_bytes: XLSX 檔案內容
        username: 操作使用者名稱

    Returns:
        匯入結果字典
    """
    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}

    logger.info(f"開始匯入受稽機關現況調查表資料，操作者: {user.username}")

    try:

        # 必填欄位
        required_fields = [
            "稽核日期",
            "辦公地點",
            "辦公單位",
            "使用者電腦數量",
        ]

        # 讀取Excel文件
        temp_file = SpooledTemporaryFile()
        temp_file.write(file_bytes)
        temp_file.seek(0)
        workbook = load_workbook(filename=temp_file, read_only=True)
        ws = workbook.active
        rows = list(ws.iter_rows(values_only=True))

        if not rows or len(rows) < 2:
            raise HTTPException(status_code=400, detail="XLSX 檔案無有效資料")

        headers = rows[0]
        header_index = {k: i for i, k in enumerate(headers)}

        if not headers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="檔案格式錯誤，請確認標題列是否正確",
            )

        # 檢查必要欄位是否存在
        missing_fields = [
            field for field in required_fields if field not in header_index
        ]
        if missing_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"XLSX 缺少必要欄位: {', '.join(missing_fields)}",
            )

        # 處理每一行資料
        management_objects = []
        update_objects = []  # 用於更新現有記錄

        for row_number, row in enumerate(rows[1:], 2):
            result["total_rows"] += 1
            error_messages = []

            def get_cell(field):
                idx = header_index.get(field)
                if idx is None:
                    return ""
                    # 避免 IndexError
                if idx >= len(row):
                    return ""
                return str(row[idx]).strip() if row[idx] is not None else ""

            # 檢查刪除標記
            delete_flag = get_cell("刪除").upper().strip()
            is_deleted = delete_flag == "Y"

            # 驗證必填欄位
            for field in required_fields:
                if not get_cell(field):
                    error_messages.append(f"缺少必填欄位: {field}")

            # 跳過空行
            if not get_cell("稽核日期"):
                continue

            # 解析民國年日期
            def parse_roc_date(date_str):
                """解析民國年日期格式，例如: 114-01-01 -> 2025-01-01 或 1140101 -> 2025-01-01"""
                if not date_str:
                    return None
                try:
                    date_str = str(date_str).strip()

                    if "-" in date_str and len(date_str) == 9:  # 民國年格式 114-01-01
                        parts = date_str.split("-")
                        if len(parts) == 3:
                            year_part = int(parts[0]) + 1911  # 民國轉西元
                            month_part = int(parts[1])
                            day_part = int(parts[2])
                            return datetime(year_part, month_part, day_part).date()
                    elif len(date_str) == 7 and date_str.isdigit():  # 舊格式 1140101
                        year_part = int(date_str[:3]) + 1911  # 民國轉西元
                        month_part = int(date_str[3:5])
                        day_part = int(date_str[5:7])
                        return datetime(year_part, month_part, day_part).date()
                    elif (
                        "-" in date_str and len(date_str) == 10
                    ):  # 西元年格式 2025-01-01
                        return datetime.strptime(date_str, "%Y-%m-%d").date()
                    else:
                        return None
                except (ValueError, IndexError):
                    return None

            # 驗證和解析日期
            audit_date = parse_roc_date(get_cell("稽核日期"))

            if not audit_date:
                error_messages.append(
                    "稽核日期格式不正確，請使用民國年格式(如:114-01-01)"
                )

            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            # 檢查是否為更新現有記錄（有ID）還是新增記錄
            audit_authority_survey_status_id = get_cell("ID").strip()

            # 準備資料
            management_data = {
                "audit_session_document_id": audit_session_document_id,
                "authority_name": get_cell("受稽機關"),
                "location": get_cell("辦公地點"),
                "department": get_cell("辦公單位"),
                "computer_numbers": int(float(get_cell("使用者電腦數量"))),
                "core_system_name": get_cell("核心資通系統名稱"),
                "admin_access_core_system_location": get_cell(
                    "系統管理員存取核心資通系統地點"
                ),
                "domain_server_location": get_cell(
                    "網域主機放地點(若無網域主機則不需填寫)"
                ),
                "admin_domain_server_access_location": get_cell(
                    "網域主機管理者存取網域主機地點"
                ),
                "is_deleted": is_deleted,
            }

            if audit_authority_survey_status_id:
                # 更新現有記錄
                try:
                    management_data["id"] = UUID(audit_authority_survey_status_id)
                    update_objects.append(management_data)
                except ValueError:
                    error_messages.append("ID格式不正確")
                    result["error_rows"].append(
                        {"row": row_number, "errors": error_messages}
                    )
                    continue
            else:
                # 新增記錄
                management_objects.append(management_data)

        # 批量匯入/更新資料庫
        async with get_gql_client() as client:
            total_imported = 0

            # 處理新增記錄
            if management_objects:
                async with get_gql_client() as c:
                    audit_authority_survey_status_entries_resp = await c.execute(
                        "app/audit_session_notifications/gql/upsert_audit_authority_survey_status.gql",
                        {"objects": management_objects},
                    )

                total_imported += len(
                    audit_authority_survey_status_entries_resp[
                        "insert_audit_authority_survey_status"
                    ]["returning"]
                )

            # 處理更新記錄
            if update_objects:
                async with get_gql_client() as c:
                    audit_authority_survey_status_entries_resp = await c.execute(
                        "app/audit_session_notifications/gql/upsert_audit_authority_survey_status.gql",
                        {"objects": update_objects},
                    )

                total_imported += len(
                    audit_authority_survey_status_entries_resp[
                        "insert_audit_authority_survey_status"
                    ]["returning"]
                )

            result["imported_count"] = total_imported

        logger.info(
            f"匯入完成，操作者: {user.username}，成功匯入: {result['imported_count']} 筆，總行數: {result['total_rows']} 筆，錯誤行數: {len(result['error_rows'])} 筆"
        )

    except Exception as e:
        logger.exception(
            "匯入受稽機關現況調查表資料失敗，操作者: %s，錯誤: %s",
            user.username,
            str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯入失敗: {str(e)}",
        )

    return result


async def export_audit_authority_survey_status_file(
    audit_session_id: UUID,
    audit_session_document_id: UUID,
    file_type: FileType = FileType.xlsx,
) -> BytesIO:

    async with get_gql_client() as client:
        # 準備查詢條件
        audit_session_year_resp = await get_audit_session_year(audit_session_id)
        # 取得受稽機關現況調查表資料
        result = await client.execute(
            "app/audit_session_notifications/gql/get_all_audit_authority_survey_status_by_audit_session_document_id.gql",
            {"audit_session_document_id": str(audit_session_document_id)},
        )

        audit_authority_survey_statuses = result.get(
            "audit_authority_survey_status", []
        )

        # 準備Excel資料 - 對應實際的Excel格式
        headers = [
            "ID",
            "稽核日期",
            "受稽機關",
            "辦公地點",
            "辦公單位",
            "使用者電腦數量",
            "核心資通系統名稱",
            "系統管理員存取核心資通系統地點",
            "網域主機放地點(若無網域主機則不需填寫)",
            "網域主機管理者存取網域主機地點",
            "刪除",
        ]

        def format_roc_date(date_obj):
            """將日期轉換為民國年格式 114-01-01"""
            if not date_obj:
                return ""
            if isinstance(date_obj, str):
                try:
                    date_obj = datetime.strptime(date_obj[:10], "%Y-%m-%d").date()
                except:
                    return date_obj
            year = date_obj.year - 1911  # 西元轉民國
            return f"{year:03d}-{date_obj.month:02d}-{date_obj.day:02d}"

        data_rows = []
        for status in audit_authority_survey_statuses:
            # 計算稽核日期（可以用填寫開始日期）
            audit_date = format_roc_date(
                audit_session_year_resp.get("on_site_audit_date")
            )

            row = [
                str(status.get("id", "")),
                audit_date,
                status.get("authority_name", ""),
                status.get("location", ""),
                status.get("department", ""),
                str(status.get("computer_numbers", "")),
                status.get("core_system_name", ""),
                status.get("admin_access_core_system_location", ""),
                status.get("domain_server_location", ""),
                status.get("admin_domain_server_access_location", ""),
                "Y" if status.get("is_deleted") else "",  # 刪除標記
            ]
            data_rows.append(row)

        # 根據檔案格式生成不同類型的檔案
        title = "受稽機關現況調查表"

        if file_type == FileType.xlsx:
            return generate_excel_with_table(title, headers, data_rows)
        elif file_type == FileType.csv:
            # 生成CSV格式
            import csv
            import io

            csv_buffer = BytesIO()
            # 使用UTF-8 BOM以確保Excel能正確顯示中文
            csv_buffer.write("\ufeff".encode("utf-8"))

            # 將資料寫入CSV
            text_buffer = io.StringIO()
            writer = csv.writer(text_buffer)
            writer.writerow(headers)
            writer.writerows(data_rows)

            csv_buffer.write(text_buffer.getvalue().encode("utf-8"))
            csv_buffer.seek(0)
            return csv_buffer
        elif file_type == FileType.docx:
            return generate_word_with_table(title, headers, data_rows)
        elif file_type in [FileType.pdf, FileType.odt]:
            # 先生成DOCX，再轉換為PDF或ODT
            docx_buffer = generate_word_with_table(title, headers, data_rows)
            if file_type == FileType.pdf:
                return convert_docx_to_pdf_odt(docx_buffer, "pdf")
            else:
                return convert_docx_to_pdf_odt(docx_buffer, "odt")
        elif file_type == FileType.ods:
            # 生成ODS格式（OpenDocument Spreadsheet）
            try:
                import pandas as pd

                df = pd.DataFrame(data_rows, columns=headers)
                ods_buffer = BytesIO()
                with pd.ExcelWriter(ods_buffer, engine="odf") as writer:
                    df.to_excel(writer, sheet_name=title, index=False)
                ods_buffer.seek(0)
                return ods_buffer
            except ImportError:
                # 如果沒有odfpy，使用Excel格式替代
                logger.warning("無法生成ODS格式，使用Excel格式替代")
                return generate_excel_with_table(title, headers, data_rows)
        else:
            # 預設使用Excel格式
            return generate_excel_with_table(title, headers, data_rows)


async def check_audit_session_document(
    audit_session_id: UUID,
    on_site_audit_date: str,
    curr_is_tech_inspection: bool,
    curr_is_industry_control: bool,
) -> bool:
    """根據當前狀態檢查並調整 audit_session_documents，添加或恢復相應的文件，並軟刪除不需要的文件"""

    is_changed = False
    on_site_audit_date = date.fromisoformat(on_site_audit_date)

    # 先查詢現有的 audit_session_documents（僅限未被軟刪除）
    async with get_gql_client() as c:
        all_docs_resp = await c.execute(
            "app/audit_session_notifications/gql/get_audit_session_documents.gql",
            {"audit_session_id": str(audit_session_id)},
        )
    all_docs = all_docs_resp.get("audit_session_documents", [])
    existing_docs = [doc for doc in all_docs if not doc["is_deleted"]]
    deleted_docs = [doc for doc in all_docs if doc["is_deleted"]]

    existing_docs_map = {
        (doc["file_type"], doc.get("file_type_id"), doc.get("dimension_name")): doc[
            "id"
        ]
        for doc in existing_docs
    }

    deleted_docs_map = {
        (doc["file_type"], doc.get("file_type_id"), doc.get("dimension_name")): doc[
            "id"
        ]
        for doc in deleted_docs
    }

    # 計算應該存在的文件列表
    desired_docs = []

    # 是否技檢
    if curr_is_tech_inspection:
        desired_docs.append(
            {
                "audit_session_id": str(audit_session_id),
                "file_type": "audit_authority_survey_status",
                "file_type_id": None,
                "dimension_name": None,
            }
        )
    # 是否工控
    if curr_is_industry_control:
        async with get_gql_client() as c:
            industry_control_checklist_document_resp = await c.execute(
                "app/audit_session_notifications/gql/get_industry_control_checklist_by_year.gql",
                {
                    "year": str(on_site_audit_date.year),
                    "phrases_name": "工控",
                    "code": "checklist_category",
                },
            )

        industry_checklist_docs = industry_control_checklist_document_resp.get(
            "checklist"
        )

        if not industry_checklist_docs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="工控查檢表不存在"
            )

        desired_docs.append(
            {
                "audit_session_id": str(audit_session_id),
                "file_type": "checklist_management",
                "file_type_id": industry_checklist_docs[0].get("id"),
                "dimension_name": "工控",
            }
        )

    # 將 desired_docs 轉換為集合
    desired_set = set()
    for doc in desired_docs:
        file_type = doc["file_type"]
        file_type_id = doc.get("file_type_id")
        dimension_name = doc.get("dimension_name")
        key = (
            (file_type, file_type_id, dimension_name)
            if file_type_id
            else (file_type, dimension_name)
        )
        desired_set.add(key)

    # 計算要添加或恢復的文件
    to_add = []
    to_restore_ids = []
    for doc in desired_docs:
        file_type = doc["file_type"]
        file_type_id = doc.get("file_type_id")
        dimension_name = doc.get("dimension_name")
        key = (
            (file_type, file_type_id, dimension_name)
            if file_type_id
            else (file_type, dimension_name)
        )
        # 特別處理 audit_authority_survey_status 的唯一性
        if file_type == "audit_authority_survey_status":
            # 檢查 deleted_docs_map 中是否存在可恢復的記錄
            matching_deleted = [
                doc_id
                for (ft, ft_id, dim), doc_id in deleted_docs_map.items()
                if ft == "audit_authority_survey_status"
                and ft_id is None
                and dim is None
            ]
            if matching_deleted:
                # 優先恢復第一個匹配的記錄
                to_restore_ids.append(matching_deleted[0])
            elif key not in existing_docs_map:
                # 僅當不存在且無可恢復記錄時才添加
                to_add.append(doc)
        elif key not in existing_docs_map:
            # 其他文件（如 checklist_management）的正常邏輯
            if key in deleted_docs_map:
                to_restore_ids.append(deleted_docs_map[key])
            else:
                to_add.append(doc)

        # 計算要軟刪除的文件
    to_delete_ids = []
    for doc in existing_docs:
        file_type = doc["file_type"]
        file_type_id = doc.get("file_type_id")
        dimension_name = doc.get("dimension_name")
        key = (
            (file_type, file_type_id, dimension_name)
            if file_type_id
            else (file_type, dimension_name)
        )
        # 僅處理 audit_authority_survey_status 和 checklist_management（工控）文件
        if file_type == "audit_authority_survey_status" and not curr_is_tech_inspection:
            to_delete_ids.append(doc["id"])
        elif (
            file_type == "checklist_management"
            and dimension_name == "工控"
            and not curr_is_industry_control
        ):
            to_delete_ids.append(doc["id"])
        # 其他文件不進行軟刪除，忽略 key not in desired_set 的情況

    # 執行添加
    if to_add:
        async with get_gql_client() as c:
            add_resp = await c.execute(
                "app/audit_session_notifications/gql/create_audit_session_documents.gql",
                {"objects": to_add},
            )
        if add_resp.get("insert_audit_session_documents"):
            is_changed = True
        else:
            logger.error("Failed to create audit session document")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="建立受稽機關核文件失敗",
            )

    # 執行恢復（將 is_deleted 設為 false）
    if to_restore_ids:
        async with get_gql_client() as c:
            restore_resp = await c.execute(
                "app/audit_session_notifications/gql/update_audit_session_documents.gql",
                {"ids": to_restore_ids, "is_deleted": False},
            )
        if restore_resp.get("update_audit_session_documents"):
            is_changed = True
        else:
            logger.error("Failed to restore audit session document")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="恢復受稽機關核文件失敗",
            )

    # 執行軟刪除
    if to_delete_ids:
        async with get_gql_client() as c:
            soft_delete_resp = await c.execute(
                "app/audit_session_notifications/gql/update_audit_session_documents.gql",
                {"ids": to_delete_ids, "is_deleted": True},
            )
            if soft_delete_resp.get("update_audit_session_documents"):
                is_changed = True
            else:
                logger.error("Failed to soft delete audit session document")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="軟刪除受稽機關核文件失敗",
                )

    return is_changed
