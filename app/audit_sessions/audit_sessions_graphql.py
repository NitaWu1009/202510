"""
Audit Sessions GraphQL Module

This module contains functions for interacting with audit sessions data via GraphQL.
"""

import logging
from datetime import datetime
from tempfile import SpooledTemporaryFile
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from openpyxl import load_workbook

from app.committee.committee_graphql import (
    check_authority_exists,
    check_phrase_by_type_exists,
)
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import parse_date_auto

logger = logging.getLogger(__name__)


async def check_audit_session_attachment_exists(
    audit_sessions_id: str,
    session_attachment_type_id: str,
) -> dict | None:
    """Check if an attachment exists for an audit session and attachment type"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/check_attachment_exists.gql",
                {
                    "audit_sessions_id": audit_sessions_id,
                    "session_attachment_type_id": session_attachment_type_id,
                },
            )

        attachments = resp.get("audit_session_attachment", [])
        return attachments[0] if attachments else None
    except Exception as e:
        logger.error(f"Error checking attachment existence: {e}")
        return None


async def get_session_attachment_type(type_id: UUID) -> dict:
    """Get session attachment type by ID"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/get_attachment_type.gql",
                {"id": str(type_id)},
            )

        attachment_type = resp.get("session_attachment_type_by_pk")
        if not attachment_type:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Attachment type with ID {type_id} not found",
            )

        return attachment_type
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching attachment type: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve attachment type data",
        )


async def upload_audit_session_attachment(
    attachment_id: str = None,
    audit_sessions_id: str = None,
    session_attachment_type_id: str = None,
    fname: str = None,
    fpath: str = None,
) -> dict:
    """Upload or update an audit session attachment"""
    async with get_gql_client() as client:
        if attachment_id:
            # Update existing attachment
            result = await client.execute(
                "app/audit_sessions/gql/update_attachment.gql",
                {
                    "id": attachment_id,
                    "fname": fname,
                    "fpath": fpath,
                },
            )
            attachment = result.get("update_audit_session_attachment_by_pk")
        else:
            # Insert new attachment
            result = await client.execute(
                "app/audit_sessions/gql/upload_attachment.gql",
                {
                    "object": {
                        "audit_sessions_id": audit_sessions_id,
                        "session_attachment_type_id": session_attachment_type_id,
                        "fname": fname,
                        "fpath": fpath,
                    }
                },
            )
            attachment = result.get("insert_audit_session_attachment_one")

    return attachment


async def get_audit_sessions_by_year(
    year: int, audit_session_ids: list[UUID] = None
) -> list:
    """
    Get audit sessions for the specified year

    Args:
        year: The ROC year to search for (e.g., 114 for 2025)

    Returns:
        A list of audit sessions
    """
    try:

        # Create date range for the specified year in proper timestamptz format
        start_date = f"{year}-01-01 00:00:00+08:00"
        end_date = f"{year}-12-31 23:59:59+08:00"

        query = {
            "is_deleted": {"_eq": False},
            "on_site_audit_date": {"_gte": start_date, "_lte": end_date},
        }
        if audit_session_ids:
            query.update({"id": {"_in": audit_session_ids}})
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/get_audit_sessions_by_year.gql",
                {
                    "where": query,
                },
            )

        audit_sessions = resp.get("audit_sessions", [])
        return audit_sessions
    except Exception as e:
        logger.error(f"Error getting audit sessions by year: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get audit sessions: {str(e)}",
        )


async def check_access_code_exists(code: str) -> bool:
    """
    Check if the access code exists in the database

    Args:
        code: The access code to check

    Returns:
        Whether the access code exists
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/check_access_code_exists.gql",
                {"code": code},
            )

        codes = resp.get("inquiry_access_code", [])
        return len(codes) > 0
    except Exception as e:
        logger.error(f"Error checking if access code exists: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check access code",
        )


async def verify_access_code(code: str) -> dict:
    """
    Verify an access code and return the associated record

    Args:
        code: The access code to verify

    Returns:
        The access code record with associated entity (committee, next_committee, or next_observer)

    Raises:
        HTTPException: If the code is invalid or expired
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/get_access_code.gql",
                {"code": code},
            )

            codes = resp.get("inquiry_access_code", [])
            if not codes:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail="無效的存取碼"
                )

            code_entry = codes[0]

            expired_at = datetime.fromisoformat(
                code_entry["expired_at"].replace("Z", "+00:00")
            )

            # Check if the code has expired
            if expired_at < datetime.now().astimezone():
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail="存取碼已過期"
                )

            return code_entry
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"驗證存取碼時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="驗證存取碼失敗",
        )


async def insert_access_code(
    committee_id: UUID = None,
    observer_id: UUID = None,
    next_committee_id: UUID = None,
    next_observer_id: UUID = None,
    code: str = None,
    expired_at=None,
) -> bool:
    """
    Insert a new access code

    Args:
        committee_id: ID of the committee (optional)
        observer_id: ID of the observer (optional)
        next_committee_id: ID of the next committee (optional)
        next_observer_id: ID of the next observer (optional)
        code: The access code
        expired_at: Expiration date

    Returns:
        True if successful
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/insert_inquiry_access_code.gql",
                {
                    "committee_id": str(committee_id) if committee_id else None,
                    "observer_id": str(observer_id) if observer_id else None,
                    "next_committee_id": (
                        str(next_committee_id) if next_committee_id else None
                    ),
                    "next_observer_id": (
                        str(next_observer_id) if next_observer_id else None
                    ),
                    "code": code,
                    "expired_at": expired_at.isoformat() if expired_at else None,
                },
            )

        return resp.get("insert_inquiry_access_code", {}).get("affected_rows", 0) > 0
    except Exception as e:
        logger.error(f"Error inserting access code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to insert access code: {str(e)}",
        )


async def insert_session_next_committees(
    next_committee_id: UUID,
    audit_session_id: UUID,
    year: int,
) -> dict:
    """
    Insert a new session next committee

    Args:
        next_committee_id: ID of the committee
        audit_session_id: ID of the audit session
        year: The year
        updated_by: Who updated it

    Returns:
        The inserted record or existing record
    """
    try:
        # 先檢查記錄是否已經存在
        async with get_gql_client() as client:
            check_resp = await client.execute(
                "app/audit_sessions/gql/check_session_next_committee_exists.gql",
                {
                    "next_committees_id": str(next_committee_id),
                    "audit_session_id": str(audit_session_id),
                    "year": year,
                },
            )

        existing_session_committee = check_resp.get("audit_session_next_committees", [])

        # 如果記錄已存在，直接返回現有記錄
        if existing_session_committee:
            return existing_session_committee[0]

        # 記錄不存在，插入新記錄
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/insert_session_next_committee.gql",
                {
                    "next_committees_id": str(next_committee_id),
                    "audit_session_id": str(audit_session_id),
                    "year": year,
                },
            )

        return resp.get("insert_audit_session_next_committees", {}).get(
            "returning", [{}]
        )[0]
    except Exception as e:
        logger.error(f"Error inserting committee session inquiry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to insert committee session inquiry: {str(e)}",
        )


async def insert_session_next_observer(
    next_observer_id: UUID,
    audit_session_id: UUID,
    year: int,
) -> dict:
    """
    Insert a new session next observer

    Args:
        next_observer_id: ID of the observer
        audit_session_id: ID of the audit session
        year: The year

    Returns:
        The inserted record or existing record
    """
    try:
        # 先檢查記錄是否已經存在
        async with get_gql_client() as client:
            check_resp = await client.execute(
                "app/audit_sessions/gql/check_session_next_observer_exists.gql",
                {
                    "next_observer_id": str(next_observer_id),
                    "audit_session_id": str(audit_session_id),
                    "year": year,
                },
            )
        existing_inquiries = check_resp.get("audit_session_next_observers", [])
        # 如果記錄已存在，直接返回現有記錄
        if existing_inquiries:
            return existing_inquiries[0]
        # 記錄不存在，插入新記錄
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/insert_session_next_observer.gql",
                {
                    "next_observers_id": str(next_observer_id),
                    "audit_session_id": str(audit_session_id),
                    "year": year,
                },
            )

        return resp.get("insert_next_observer_session_inquiries", {}).get(
            "returning", [{}]
        )[0]
    except Exception as e:
        logger.error(f"Error inserting observer session inquiry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to insert observer session inquiry: {str(e)}",
        )


async def check_audit_group_exists(name: str, year: int):
    """檢查組別是否存在
    Args:
        name: 組別名稱

    Returns:
        組別，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/get_group_setting.gql",
                {"name": name, "year": year},
            )

        audit_groups = resp.get("audit_group_setting", [])
        return audit_groups[0] if audit_groups else None
    except Exception as e:
        logger.error(f"Error checking if audit_group exists: {e}")
        return None


async def check_auditor_exists(name: str):
    """檢查稽核領隊是否存在
    Args:
        name: 稽核領隊姓名

    Returns:
        稽核領隊，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/audit_sessions/gql/get_auditor_by_name.gql",
                {"name": name},
            )

        auditors = resp.get("auditor", [])
        return auditors[0] if auditors else None
    except Exception as e:
        logger.error(f"Error checking if auditor exists: {e}")
        return None


async def check_next_committee_exists(name: str, year: int):
    """檢查場次負責人是否存在
    Args:
        name: 場次負責人姓名

    Returns:
        場次負責人，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/get_next_committee_by_name_year.gql",
                {"name": name, "year": year},
            )

        next_committees = resp.get("next_committees", [])
        return next_committees[0] if next_committees else None
    except Exception as e:
        logger.error(f"Error checking if next_committee exists: {e}")
        return None


async def validate_and_import_audit_sessions_xlsx(
    file_bytes: bytes, username: str
) -> dict:
    """
    驗證並匯入稽核場次 XLSX 資料

    Args:
        file_bytes: XLSX bytes file
        username: 執行匯入的用戶名稱

    Returns:
        匯入結果
    """

    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}

    try:
        # 檢查所需欄位 (排除 ID 欄位)
        fields = [
            "ID",
            "受稽機關",
            "實地稽核日期",
            "技術檢測日期(起)",
            "技術檢測日期(迄)",
            "CI巡檢日期",
            "組別",
            "工控",
            "技檢",
            "CI領域",
            "稽核類型",
            "稽核方式",
            "稽核領隊",
            "場次負責人",
            "會員地址(縣市)",
            "會員地址(地區)",
            "會員地址",
            "狀態",
        ]
        required_fields = [
            "受稽機關",
            "實地稽核日期",
            "組別",
            "CI領域",
            "稽核類型",
            "稽核方式",
            "稽核領隊",
            "場次負責人",
            "會員地址(縣市)",
            "會員地址(地區)",
            "會員地址",
            "狀態",
        ]
        temp_file = SpooledTemporaryFile()
        temp_file.write(file_bytes)
        temp_file.seek(0)
        workbook = load_workbook(filename=temp_file, read_only=True)
        ws = workbook.active
        rows = list(ws.iter_rows(values_only=True))

        if not rows or len(rows) < 3:
            raise HTTPException(status_code=400, detail="XLSX 檔案無有效資料")

        headers = rows[0]
        header_index = {k: i for i, k in enumerate(headers)}
        if not headers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="檔案格式錯誤，請確認標題列是否正確",
            )

        missing_fields = [field for field in fields if field not in header_index]
        if missing_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"XLSX 缺少必要欄位: {', '.join(missing_fields)}",
            )
        # 處理每一行
        row_number, audit_sessions = 0, []
        for row_number, row in enumerate(rows[2:], 2):
            result["total_rows"] += 1

            # 基本欄位驗證
            error_messages = []

            def get_cell(field):
                idx = header_index[field]
                return str(row[idx]).strip() if row[idx] is not None else ""

            for field in required_fields:
                if not get_cell(field):
                    error_messages.append(f"缺少必填欄位: {field}")
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue
            try:
                on_site_audit_date = parse_date_auto(get_cell("實地稽核日期"))
            except ValueError as e:
                logger.warning(f"parse on_site_audit_date err: {e}")
                error_messages.append(
                    f"實地稽核日期無法被解析: {get_cell('實地稽核日期')}"
                )
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue
            year = datetime.strptime(on_site_audit_date, "%Y-%m-%d").year

            # 驗證受稽機關存在
            authority = await check_authority_exists(get_cell("受稽機關"))
            if not authority:
                error_messages.append(f"找不到機構: {get_cell('受稽機關')}")
            # 驗證組別
            audit_group = await check_audit_group_exists(get_cell("組別"), year)
            if not audit_group:
                error_messages.append(f"找不到組別: {get_cell('組別')}")

            # CI領域
            ci_domain = await check_phrase_by_type_exists(
                get_cell("CI領域"), "ci_domain"
            )
            if not ci_domain:
                error_messages.append(f"找不到CI領域: {get_cell('CI領域')}")

            # 稽核類型
            audit_category = await check_phrase_by_type_exists(
                get_cell("稽核類型"), "audit_category"
            )
            if not audit_category:
                error_messages.append(f"找不到稽核類型: {get_cell('稽核類型')}")

            # 稽核方式
            audit_method = await check_phrase_by_type_exists(
                get_cell("稽核方式"), "audit_method"
            )
            if not audit_method:
                error_messages.append(f"找不到稽核方式: {get_cell('稽核方式')}")

            # 場次負責人
            auditor = await check_auditor_exists(get_cell("場次負責人"))
            if not auditor:
                error_messages.append(f"找不到場次負責人: {get_cell('場次負責人')}")

            # 稽核領隊（稽核委員）
            next_committee = await check_next_committee_exists(
                get_cell("稽核領隊"), year
            )
            if not next_committee:
                error_messages.append(f"找不到稽核領隊: {get_cell('稽核領隊')}")
            # 場次狀態
            audit_status = await check_phrase_by_type_exists(
                get_cell("狀態"), "audit_session_status"
            )
            if not audit_status:
                error_messages.append(f"找不到狀態: {get_cell('狀態')}")

            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            # 解析布林值欄位
            is_industry_control = True if get_cell("工控") == "是" else False
            is_tech_inspection = True if get_cell("技檢") == "是" else False
            audit_sesion_id = get_cell("ID") if get_cell("ID") else uuid4()
            audit_session = {
                "id": audit_sesion_id,
                "authority_id": authority["id"],
                "on_site_audit_date": parse_date_auto(get_cell("實地稽核日期")),
                "tech_audit_start_date": (
                    parse_date_auto(get_cell("技術檢測日期(起)"))
                    if get_cell("技術檢測日期(起)")
                    else None
                ),
                "tech_audit_end_date": (
                    parse_date_auto(get_cell("技術檢測日期(迄)"))
                    if get_cell("技術檢測日期(迄)")
                    else None
                ),
                "ci_audit_date": (
                    parse_date_auto(get_cell("CI巡檢日期"))
                    if get_cell("CI巡檢日期")
                    else None
                ),
                "audit_group_id": audit_group["id"],
                "is_industry_control": is_industry_control,
                "is_tech_inspection": is_tech_inspection,
                "ci_domain_id": ci_domain["id"],
                "audit_category_id": audit_category["id"],
                "audit_method_id": audit_method["id"],
                "audit_leader_id": next_committee["id"],
                "audit_manager_id": auditor["id"],
                "meet_addr_city": get_cell("會員地址(縣市)"),
                "meet_addr_dist": get_cell("會員地址(地區)"),
                "meet_addr_road": get_cell("會員地址"),
                "status_id": audit_status["id"],
                "updated_by": username,
            }
            audit_sessions.append(audit_session)
        if not result["error_rows"]:
            async with get_gql_client() as client:
                await client.execute(
                    "app/audit_sessions/gql/insert_audit_sessions.gql",
                    {"objects": audit_sessions},
                )
                result["imported_count"] = len(audit_sessions)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating and importing audit sessions XLSX: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )

    return result
