"""Observer GraphQL query utilities

This module contains helper functions for common GraphQL queries related to observers.
"""

import copy
import logging
from datetime import datetime
from tempfile import SpooledTemporaryFile
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from fastapi.security import HTTPBearer
from openpyxl import load_workbook

from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_dt_now_with_tz

logger = logging.getLogger(__name__)

security = HTTPBearer()


async def get_observer_by_pk(observer_id: UUID) -> dict:
    """取得指定 ID 的觀察員詳細資料"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_observer.gql",
                {"id": str(observer_id)},
            )

        observer = resp.get("observer_by_pk")
        if not observer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Observer not found"
            )

        return observer
    except Exception as e:
        logger.error(f"Error fetching observer data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve observer data",
        )


async def get_next_observer_attachment(
    next_observer_id: UUID,
    attachment_type: str,
    year: int | None = None,
) -> dict:
    """取得年度觀察員最新的特定類型附件，可選擇指定年份"""
    try:
        variables = {
            "next_observers_id": str(next_observer_id),
            "type": attachment_type,
        }
        if year:
            variables["audit_year"] = year

        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_next_attachment.gql",
                variables,
            )

        attachments = resp.get("next_observer_attachment", [])
        if not attachments:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No {attachment_type} attachment found for this observer",
            )

        return attachments[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching observer attachment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve attachment",
        )


async def check_next_observer_attachment_exists(
    next_observer_id: str,
    type: str,
    year: int,
) -> dict | None:
    """檢查觀察員附件是否存在，若存在則返回該附件資料"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_next_attachment_exists.gql",
                {
                    "next_observers_id": next_observer_id,
                    "type": type,
                    "audit_year": year,
                },
            )

        attachments = resp.get("next_observer_attachment", [])
        return attachments[0] if attachments else None
    except Exception as e:
        logger.error(f"Error checking attachment existence: {e}")
        return None


async def upload_next_observer_attachment(
    next_observer_id: str,
    fname: str,
    fpath: str,
    type: str,
    year: int,
) -> dict:
    """上傳年度觀察員附件到資料庫"""
    # 先檢查是否已有紀錄
    existing_attachment = await check_next_observer_attachment_exists(
        next_observer_id=next_observer_id, type=type, year=year
    )

    async with get_gql_client() as client:
        if existing_attachment:
            # 更新現有紀錄
            result = await client.execute(
                "app/observer/gql/update_next_attachment.gql",
                {
                    "id": existing_attachment["id"],
                    "fname": fname,
                    "fpath": fpath,
                },
            )
            attachment = result.get("update_next_observer_attachment_by_pk")
        else:
            # 新增紀錄
            result = await client.execute(
                "app/observer/gql/upload_next_attachment.gql",
                {
                    "object": {
                        "next_observers_id": next_observer_id,
                        "fname": fname,
                        "fpath": fpath,
                        "type": type,
                        "audit_year": year,
                    }
                },
            )
            attachment = result.get("insert_next_observer_attachment_one")

    return attachment


async def get_next_observers_by_year(year: int) -> list[dict]:
    """取得指定年份的推薦觀察員列表"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_next_observers_by_year.gql",
                {"year": year},
            )

        next_observers = resp.get("next_observers", [])
        return next_observers
    except Exception as e:
        logger.error(f"Error fetching next observers data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve next observers data",
        )


async def search_observers_by_year(year: int) -> list[dict]:
    """
    直接從observer資料表搜尋符合年份條件的觀察員

    Args:
        year: 要搜尋的年份

    Returns:
        符合條件的觀察員列表
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/search_observers_by_year.gql",
                {"year": year},
            )
            observers = resp.get("next_observers", [])
            return observers
    except Exception as e:
        logger.error(f"Error fetching observer data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve observer data",
        )


async def check_access_code_exists(code: str) -> bool:
    """
    檢查指定的存取碼是否已存在於資料庫

    Args:
        code: 要檢查的存取碼

    Returns:
        存取碼是否已存在
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_access_code_exists.gql",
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


async def update_observer_inquiry_access_code(
    recommender_inquirie_id: UUID, code: str, expired_at
):
    async with get_gql_client() as client:
        await client.execute(
            "app/observer/gql/update_observer_inquiry.gql",
            {
                "id": recommender_inquirie_id,
                "code": code,
                "expired_at": expired_at.isoformat(),
            },
        )


async def insert_observer_inquiries_access_code(
    recommender_inquiries_id: UUID,
    code: str,
    expired_at,
    next_year: int,
    obsever_id: UUID,
    updated_by: str,
) -> dict:
    """
    將存取碼插入資料庫

    Args:
        recommender_observer_inquiries_id: 觀察員推薦信ID
        committee_id: 觀察員ID
        code: 存取碼
        expired_at: 過期時間

    Returns:
        插入的存取碼記錄
    """
    try:
        async with get_gql_client() as client:
            await client.execute(
                "app/observer/gql/insert_recommender_inquiries.gql",
                {
                    "object": {
                        "pre_observer_id": obsever_id,
                        "year": next_year,
                        "id": recommender_inquiries_id,
                        "updated_by": updated_by,
                    }
                },
            )
            await client.execute(
                "app/observer/gql/insert_access_code.gql",
                {
                    "object": {
                        "recommender_observer_inquiries_id": recommender_inquiries_id,
                        "code": code,
                        "expired_at": expired_at.isoformat(),
                    }
                },
            )

    except Exception as e:
        logger.error(f"Error inserting access code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to insert access code",
        )


async def insert_next_observer_selected_access_code(
    next_observer_id: UUID,
    code: str,
    expired_at,
) -> dict:
    """
    將存取碼插入資料庫

    Args:
        next_observer_id: 下屆觀察員ID
        code: 存取碼
        expired_at: 過期時間

    Returns:
        插入的存取碼記錄
    """
    try:
        async with get_gql_client() as client:
            await client.execute(
                "app/observer/gql/insert_access_code.gql",
                {
                    "object": {
                        "next_observer_id": next_observer_id,
                        "code": code,
                        "expired_at": expired_at.isoformat(),
                    }
                },
            )

    except Exception as e:
        logger.error(f"Error inserting access code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to insert access code",
        )


async def verify_observer_access_code(code: str) -> dict:
    """
    驗證觀察員存取碼並取得相關觀察員資料

    Args:
        code: 要驗證的存取碼

    Returns:
        包含觀察員資料的字典，若驗證失敗則拋出例外
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_access_code.gql",
                {"code": code},
            )

        codes = resp.get("inquiry_access_code", [])

        if not codes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無效的存取碼"
            )

        code_entry = codes[0]
        expired_at = datetime.fromisoformat(code_entry["expired_at"])

        # Check if code has expired
        if expired_at < get_dt_now_with_tz():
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


async def get_next_observer_by_id(next_observer_id: str) -> dict:
    """
    根據ID獲取推薦觀察員詳細資料

    Args:
        next_observer_id: 推薦觀察員ID

    Returns:
        推薦觀察員詳細資料
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_next_observer_by_id.gql",
                {"id": next_observer_id},
            )

        next_observer = resp.get("next_observers_by_pk")
        if not next_observer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Next observer not found"
            )

        return next_observer
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching next observer data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve next observer data",
        )


async def get_next_observers_by_year(year: int) -> dict:
    """
    根據年份取得所有觀察員詳細資料

    Args:
        year: 當年度

    Returns:
        取得對應年度的所有觀察員
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_next_observers_by_year.gql",
                {"year": str(year)},
            )

        next_observers = resp.get("next_observers")
        if not next_observers:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Next observer not found"
            )

        return next_observers
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching next observer data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve next observer data",
        )


async def insert_observer(observer_data: dict) -> dict:
    """
    新增觀察員

    Args:
        observer_data: 觀察員資料

    Returns:
        新增的觀察員資料
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/insert_observer.gql",
                {"object": observer_data},
            )

        observer = resp.get("insert_observer_one")
        if not observer:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to insert observer",
            )

        return observer
    except Exception as e:
        logger.error(f"Error inserting observer: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to insert observer",
        )


async def get_observers_for_status_update(one_year_ago: datetime) -> list[dict]:
    """獲取需要更新訓練狀態的觀察員列表（排除已完訓、未通過，且上次狀態更新超過一年的）"""
    logger.info(f"時間: {one_year_ago}")
    try:
        async with get_gql_client() as client:
            result = await client.execute(
                "app/observer/gql/get_observers_for_status_update.gql",
                {"timestamp": one_year_ago.isoformat()},
            )
            return result.get("observer", [])
    except Exception as e:
        logger.error(f"獲取需要更新訓練狀態的觀察員列表時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="獲取需要更新訓練狀態的觀察員列表失敗",
        )


async def get_train_statuses() -> list[dict]:
    """獲取所有訓練狀態"""

    try:
        async with get_gql_client() as client:
            result = await client.execute(
                "app/observer/gql/get_train_statuses.gql", variable_values={}
            )
            return result.get("observer_train_status", [])
    except Exception as e:
        logger.error(f"獲取訓練狀態列表時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="獲取訓練狀態列表失敗",
        )


async def update_observer_train_status(
    observer_id: UUID, train_status_id: UUID
) -> dict:
    """更新觀察員的訓練狀態"""
    try:
        async with get_gql_client() as client:
            result = await client.execute(
                "app/observer/gql/update_observer_train_status.gql",
                {
                    "id": str(observer_id),
                    "observer_train_status_id": str(train_status_id),
                },
            )
            return result.get("update_observer_by_pk")
    except Exception as e:
        logger.error(f"更新觀察員({observer_id})訓練狀態時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新觀察員訓練狀態失敗: {str(e)}"[:100],
        )


async def export_observers(filter_params: dict) -> list[dict]:
    """
    Export observers with the specified filters.

    Args:
        filter_params: Dictionary containing GraphQL filter conditions

    Returns:
        List of observer data
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/export_observers.gql",
                {"where": filter_params},
            )

        observers = resp.get("observer", [])
        return observers
    except Exception as e:
        logger.error(f"Error exporting observers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export observers data",
        )


async def export_next_observers(filter_params: dict) -> list[dict]:
    """
    Export next observers with the specified filters.

    Args:
        filter_params: Dictionary containing GraphQL filter conditions

    Returns:
        List of next observer data
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/export_next_observers.gql",
                {"where": filter_params},
            )

        next_observers = resp.get("next_observers", [])
        return next_observers
    except Exception as e:
        logger.error(f"Error exporting next observers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export next observers data",
        )


async def export_selection_next_observers(filter_params: dict) -> list[dict]:
    """
    Export selection next observers with the specified filters.

    Args:
        filter_params: Dictionary containing GraphQL filter conditions

    Returns:
        List of next observer data
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_selection_next_observer.gql",
                {"where": filter_params},
            )

        next_observers = resp.get("next_observers", [])
        return next_observers
    except Exception as e:
        logger.error(f"Error exporting selection next observers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export selection next observers data",
        )


async def check_authority_exists(authority_name: str) -> dict | None:
    """
    檢查機構是否存在

    Args:
        authority_name: 機構名稱

    Returns:
        機構資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_authority_exists.gql",
                {"authority_name": authority_name},
            )

        authorities = resp.get("authorities", [])
        return authorities[0] if authorities else None
    except Exception as e:
        logger.error(f"Error checking if authority exists: {e}")
        return None


async def check_role_exists(role_value: str) -> dict | None:
    """
    檢查角色是否存在

    Args:
        role_value: 角色值

    Returns:
        角色資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_role_exists.gql",
                {"value": role_value},
            )

        statuses = resp.get("observer_train_status", [])
        return statuses[0] if statuses else None
    except Exception as e:
        logger.error(f"Error checking if role exists: {e}")
        return None


async def check_dimension_exists(dimension_name: str) -> dict | None:
    """
    檢查構面是否存在

    Args:
        dimension_name: 維度名稱

    Returns:
        維度資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_dimension_exists.gql",
                {"name": dimension_name},
            )

        dimensions = resp.get("phrases", [])
        return dimensions[0] if dimensions else None
    except Exception as e:
        logger.error(f"Error checking if dimension exists: {e}")
        return None


async def check_observer_train_status_exists(
    observer_train_status_name: str,
) -> dict | None:
    """
    檢查身份是否存在

    Args:
        observer_train_status_name: 身份名稱

    Returns:
        維度資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_observer_train_status_exists.gql",
                {"name": observer_train_status_name},
            )

        observer_train_status = resp.get("observer_train_status", [])
        return observer_train_status[0] if observer_train_status else None
    except Exception as e:
        logger.error(f"Error checking if observer_train_status exists: {e}")
        return None


async def check_clothes_size_exists(
    clothes_size_name: str,
) -> dict | None:
    """
    檢查背心尺寸是否存在

    Args:
        clothes_size_name: 身份名稱

    Returns:
        維度資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_clothes_size_exists.gql",
                {"size": clothes_size_name},
            )

        clothes_sizes = resp.get("clothes_size", [])
        return clothes_sizes[0] if clothes_sizes else None
    except Exception as e:
        logger.error(f"Error checking if clothes_size exists: {e}")
        return None


async def check_diet_type_exists(
    diet_type_name: str,
) -> dict | None:
    """
    檢查飲食是否存在

    Args:
        diet_type_name: 身份名稱

    Returns:
        維度資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_diet_type_exists.gql",
                {"name": diet_type_name},
            )

        diet_types = resp.get("phrases", [])
        return diet_types[0] if diet_types else None
    except Exception as e:
        logger.error(f"Error checking if diet_type exists: {e}")
        return None


async def check_observer_name_email_exists(name: str, email: str) -> dict | None:
    """
    檢查觀察員是否已存在 (依據姓名和電子郵件)

    Args:
        name: 觀察員姓名
        email: 觀察員電子郵件

    Returns:
        觀察員資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_observer_name_email_exists.gql",
                {"name": name, "email": email},
            )

        observers = resp.get("observer", [])
        return observers[0] if observers else None
    except Exception as e:
        logger.error(f"Error checking if observer exists by name and email: {e}")
        return None


async def check_next_observer_name_email_exists(
    name: str, email: str, year: int
) -> dict | None:
    """
    檢查年度觀察員是否已存在 (依據姓名、電子郵件和年份)

    Args:
        name: 觀察員姓名
        email: 觀察員電子郵件
        year: 年度

    Returns:
        年度觀察員資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/check_next_observer_name_email_exists.gql",
                {"name": name, "email": email, "year": year},
            )

        observers = resp.get("next_observers", [])
        return observers[0] if observers else None
    except Exception as e:
        logger.error(
            f"Error checking if next observer exists by name, email, and year: {e}"
        )
        return None


async def insert_next_observer(observer_data: dict, next_observer_data: dict) -> dict:
    """
    新增年度觀察員

    Args:
        next_observer_data: 年度觀察員資料

    Returns:
        新增的年度觀察員資料
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/insert_observer.gql",
                {"object": observer_data},
            )
            resp = await client.execute(
                "app/observer/gql/insert_next_observer.gql",
                {"object": next_observer_data},
            )

        next_observer = resp.get("insert_next_observers_one")
        if not next_observer:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to insert next observer",
            )

        return next_observer
    except Exception as e:
        logger.error(f"Error inserting next observer: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to insert next observer",
        )


async def validate_and_import_observer_csv(file_bytes: bytes) -> dict:
    """
    驗證並匯入觀察員 XLSX 資料

    Args:
        file_bytes: XLSX bytes file

    Returns:
        匯入結果
    """

    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}

    try:
        # 檢查所需欄位
        fields = [
            "機關名稱",
            "上級機關",
            "中央目的事業主管機關",
            "姓名",
            "聯絡電話",
            "E-mail",
            "構面",
            "身份",
            "職稱",
            "是否參加教育訓練",
            "背心尺寸",
            "單位",
            "稽核特殊表現",
            "車牌",
            "飲食",
            "起始年度",
            "備註",
        ]
        required_fields = [
            "機關名稱",
            "姓名",
            "聯絡電話",
            "E-mail",
            "構面",
            "職稱",
        ]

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

        missing_fields = [field for field in fields if field not in header_index]
        if missing_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"XLSX 缺少必要欄位: {', '.join(missing_fields)}",
            )
        # 處理每一行
        row_number = 0
        for row_number, row in enumerate(rows[1:], 2):
            result["total_rows"] += 1

            # 基本欄位驗證
            error_messages = []

            def get_cell(field):
                idx = header_index[field]
                return str(row[idx]).strip() if row[idx] is not None else ""

            for field in required_fields:
                if not get_cell(field):
                    error_messages.append(f"缺少必填欄位: {field}")
            # 驗證機構存在
            authority = None
            if not error_messages:
                authority = await check_authority_exists(get_cell("機關名稱"))
                if not authority:
                    error_messages.append(f"找不到機構: {get_cell('機關名稱')}")

            # 驗證構面存在
            dimension = None
            if not error_messages and get_cell("構面"):
                dimension = await check_dimension_exists(get_cell("構面"))
                if not dimension:
                    error_messages.append(f"找不到構面: {get_cell('構面')}")
                    continue

            # 驗證身份存在
            observer_train_status = None
            if not error_messages and get_cell("身份"):
                observer_train_status = await check_observer_train_status_exists(
                    get_cell("身份")
                )
                if not observer_train_status:
                    error_messages.append(f"找不到身份: {get_cell('身份')}")

            # 驗證身份存在
            clothes_size = None
            if not error_messages and get_cell("背心尺寸"):
                clothes_size = await check_clothes_size_exists(get_cell("背心尺寸"))
                if not clothes_size:
                    error_messages.append(f"找不到背心尺寸: {get_cell('背心尺寸')}")

            # 驗證飲食存在
            diet_type = None
            if not error_messages and get_cell("飲食"):
                diet_type = await check_diet_type_exists(get_cell("飲食"))
                if not diet_type:
                    error_messages.append(f"找不到飲食: {get_cell('飲食')}")

            # 檢查觀察員是否已存在 (姓名+email)
            if not error_messages:
                existing_observer = await check_observer_name_email_exists(
                    get_cell("姓名"), get_cell("E-mail")
                )
                if existing_observer:
                    error_messages.append(
                        f"觀察員 '{get_cell('姓名')}'已存在，請檢查姓名和電子郵件是否正確"
                    )

            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            phone_number = get_cell("聯絡電話")
            if phone_number and phone_number.startswith("9"):
                phone_number = "0" + phone_number
            # 準備插入年度觀察員資料

            observer_data = {
                "authority_id": authority["id"],
                "name": get_cell("姓名"),
                "phone_number": phone_number,
                "email": get_cell("E-mail"),
                "dimension_id": dimension["id"],
                "job_title": get_cell("職稱"),
                "is_educated": True if get_cell("是否參加教育訓練") == "是" else False,
                "division": get_cell("單位"),
                "special_feedback": get_cell("稽核特殊表現"),
                "plate": get_cell("車牌"),
                "begin_year": get_cell("起始年度"),
                "comments": get_cell("備註"),
            }
            if clothes_size:
                observer_data["clothes_size_id"] = clothes_size["id"]
            if observer_train_status:
                observer_data["observer_train_status_id"] = observer_train_status["id"]
            if diet_type:
                observer_data["diet_type_id"] = diet_type["id"]

            # 插入資料
            try:
                await insert_observer(observer_data)
                result["imported_count"] += 1
            except Exception as e:
                logger.error(f"Error inserting observer data: {e}")
                result["error_rows"].append(
                    {"row": row_number, "errors": [f"新增觀察員失敗: {str(e)}"]}
                )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating and importing observer CSV: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )

    if result["error_rows"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result,
        )
    return result


async def validate_and_import_next_observer_xlsx(
    file_bytes: bytes, username: str
) -> dict:
    """
    驗證並匯入年度觀察員 XLSX 資料

    Args:
        file_bytes: XLSX bytes file
        username: 執行匯入的用戶名稱
    Returns:
        匯入結果
    """

    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}

    try:
        # 檢查所需欄位
        fields = [
            "年度",
            "機關名稱",
            "上級機關",
            "中央目的事業主管機關",
            "姓名",
            "聯絡電話",
            "E-mail",
            "構面",
            "身份",
            "職稱",
            "是否參加教育訓練",
            "背心尺寸",
            "單位",
            "稽核特殊表現",
            "車牌",
            "飲食",
            "起始年度",
            "備註",
        ]
        required_fields = [
            "年度",
            "機關名稱",
            "姓名",
            "聯絡電話",
            "E-mail",
            "構面",
            "職稱",
        ]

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

        missing_fields = [field for field in fields if field not in header_index]
        if missing_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"XLSX 缺少必要欄位: {', '.join(missing_fields)}",
            )
        # 處理每一行
        row_number = 0
        for row_number, row in enumerate(rows[1:], 2):
            result["total_rows"] += 1

            # 基本欄位驗證
            error_messages = []

            def get_cell(field):
                idx = header_index[field]
                return str(row[idx]).strip() if row[idx] is not None else ""

            for field in required_fields:
                if not get_cell(field):
                    error_messages.append(f"缺少必填欄位: {field}")
            # 驗證機構存在
            authority = None
            if not error_messages:
                authority = await check_authority_exists(get_cell("機關名稱"))
                if not authority:
                    error_messages.append(f"找不到機構: {get_cell('機關名稱')}")

            # 驗證構面存在
            dimension = None
            if not error_messages and get_cell("構面"):
                dimension = await check_dimension_exists(get_cell("構面"))
                if not dimension:
                    error_messages.append(f"找不到構面: {get_cell('構面')}")
                    continue

            # 驗證身份存在
            observer_train_status = None
            if not error_messages and get_cell("身份"):
                observer_train_status = await check_observer_train_status_exists(
                    get_cell("身份")
                )
                if not observer_train_status:
                    error_messages.append(f"找不到身份: {get_cell('身份')}")

            # 驗證衣服尺寸存在
            clothes_size = None
            if not error_messages and get_cell("背心尺寸"):
                clothes_size = await check_clothes_size_exists(get_cell("背心尺寸"))
                if not clothes_size:
                    error_messages.append(f"找不到背心尺寸: {get_cell('背心尺寸')}")

            # 驗證飲食存在
            diet_type = None
            if not error_messages and get_cell("飲食"):
                diet_type = await check_diet_type_exists(get_cell("飲食"))
                if not diet_type:
                    error_messages.append(f"找不到飲食: {get_cell('飲食')}")

            # 檢查年度觀察員是否已存在 (姓名+email+年度)
            if not error_messages:
                year = int(get_cell("年度"))
                existing_observer = await check_next_observer_name_email_exists(
                    get_cell("姓名"), get_cell("E-mail"), year
                )
                if existing_observer:
                    error_messages.append(
                        f"年度觀察員 '{get_cell('姓名')}' (email: {get_cell('E-mail')}, 年度: {year}) 已存在"
                    )

            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            phone_number = get_cell("聯絡電話")
            if phone_number and phone_number.startswith("9"):
                phone_number = "0" + phone_number
            # 準備插入年度觀察員資料

            next_observer_data = {
                "year": int(get_cell("年度")),
                "authority_id": authority["id"],
                "name": get_cell("姓名"),
                "phone_number": phone_number,
                "email": get_cell("E-mail"),
                "dimension_id": dimension["id"],
                "job_title": get_cell("職稱"),
                "is_educated": True if get_cell("是否參加教育訓練") == "是" else False,
                "division": get_cell("單位"),
                "special_feedback": get_cell("稽核特殊表現"),
                "plate": get_cell("車牌"),
                "begin_year": get_cell("起始年度"),
                "comments": get_cell("備註"),
                "updated_by": username,
            }
            if clothes_size:
                next_observer_data["clothes_size_id"] = clothes_size["id"]
            if observer_train_status:
                next_observer_data["observer_train_status_id"] = observer_train_status[
                    "id"
                ]
            if diet_type:
                next_observer_data["diet_type_id"] = diet_type["id"]

            # 建立 觀察員資料庫資料 並建立關聯
            observer_data = copy.deepcopy(next_observer_data)
            for key in ["year", "updated_by"]:
                observer_data.pop(key, None)
            observer_id = uuid4()
            observer_data["id"] = observer_id
            next_observer_data.update(
                {"is_selected": True, "is_agree": True, "observer_id": observer_id}
            )
            # 插入資料
            try:
                await insert_next_observer(observer_data, next_observer_data)
                result["imported_count"] += 1
            except Exception as e:
                logger.error(f"Error inserting next observer: {e}")
                result["error_rows"].append(
                    {"row": row_number, "errors": [f"新增年度觀察員失敗: {str(e)}"]}
                )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating and importing next observer CSV: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )
    if result["error_rows"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result,
        )
    return result
