"""committee GraphQL query utilities

This module contains helper functions for common GraphQL queries related to committee.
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

logger = logging.getLogger(__name__)

security = HTTPBearer()


async def search_committees_by_year(year: int) -> list[dict]:
    """
    直接從committee資料表搜尋符合年份條件的委員

    Args:
        year: 要搜尋的年份

    Returns:
        符合條件的委員列表
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/search_committees_by_year.gql",
                {"year": year},
            )
            committees = resp.get("next_committees", [])
            return committees
    except Exception as e:
        logger.error(f"Error fetching committee data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve committee data",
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
                "app/committee/gql/check_access_code_exists.gql",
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


async def insert_committee_inquiries_access_code(
    recommender_inquiries_id: UUID,
    next_year: int,
    committee_id: UUID,
    code: str,
    expired_at,
    updated_by: str,
) -> dict:
    """
    將存取碼插入資料庫

    Args:
        recommender_observer_inquiries_id: 委員推薦信ID
        committee_id: 委員ID
        code: 存取碼
        expired_at: 過期時間

    Returns:
        插入的存取碼記錄
    """
    try:

        async with get_gql_client() as client:
            await client.execute(
                "app/committee/gql/insert_committee_inquiries.gql",
                {
                    "object": {
                        "pre_committee_id": committee_id,
                        "year": next_year,
                        "id": recommender_inquiries_id,
                        "updated_by": updated_by,
                    }
                },
            )
            await client.execute(
                "app/committee/gql/insert_access_code.gql",
                {
                    "object": {
                        "recommender_committee_inquiries_id": recommender_inquiries_id,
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


async def insert_next_committee_selected_access_code(
    next_committee_id: UUID,
    code: str,
    expired_at,
) -> dict:
    """
    將存取碼插入資料庫

    Args:
        next_committee_id: 下屆稽核委員ID
        code: 存取碼
        expired_at: 過期時間

    Returns:
        插入的存取碼記錄
    """
    try:

        async with get_gql_client() as client:
            await client.execute(
                "app/committee/gql/insert_access_code.gql",
                {
                    "object": {
                        "next_committee_id": next_committee_id,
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


async def verify_committee_access_code(code: str) -> dict:
    """
    驗證委員存取碼並取得相關委員資料

    Args:
        code: 要驗證的存取碼

    Returns:
        包含委員資料的字典，若驗證失敗則拋出例外
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/get_access_code.gql",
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


async def get_next_committee_by_id(next_committee_id: str) -> dict:
    """
    根據ID獲取推薦委員詳細資料

    Args:
        next_committee_id: 推薦委員ID

    Returns:
        推薦委員詳細資料
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/get_next_committee_by_id.gql",
                {"id": next_committee_id},
            )

        next_committee = resp.get("next_committees_by_pk")
        if not next_committee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Next committee not found"
            )

        return next_committee
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching next committee data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve next committee data",
        )


async def check_committee_exists(committee_id: str) -> dict | None:
    """
    檢查委員是否存在

    Args:
        committee_id: 委員ID

    Returns:
        委員資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_committee_exists.gql",
                {"id": committee_id},
            )

        committee = resp.get("committee_by_pk")
        return committee
    except Exception as e:
        logger.error(f"Error checking if committee exists: {e}")
        return None


async def search_next_committees_by_year(year: int) -> list[dict]:
    """
    根據年份搜尋尚未被選擇且尚未表達同意的推薦委員列表

    Args:
        year: 要搜尋的年份

    Returns:
        符合條件的推薦委員列表
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/search_next_committees_by_year.gql",
                {"year": year},
            )
        return resp.get("next_committees", [])
    except Exception as e:
        logger.error(f"Error fetching next committees by year: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="查詢推薦委員資料失敗",
        )


async def search_next_committees_by_ids(ids: list[str]) -> list[dict]:
    """
    根據ID列表搜尋推薦委員

    Args:
        ids: 推薦委員ID列表

    Returns:
        符合條件的推薦委員列表
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/search_next_committees_by_ids.gql",
                {"ids": ids},
            )
        return resp.get("next_committees", [])
    except Exception as e:
        logger.error(f"Error fetching next committees by ids: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="查詢推薦委員資料失敗",
        )


async def check_next_committee_attachment_exists(
    next_committee_id: str,
    type: str,
    audit_year: int,
) -> dict | None:
    """檢查稽核委員附件是否存在，若存在則返回該附件資料"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_next_attachment_exists.gql",
                {
                    "next_committee_id": next_committee_id,
                    "type": type,
                    "audit_year": audit_year,
                },
            )

            attachments = resp.get("next_committee_attachment", [])
            return attachments[0] if attachments else None
    except Exception as e:
        logger.error(f"Error checking attachment existence: {e}")
        return None


async def upload_next_committee_attachment(
    next_committee_id: str,
    fname: str,
    fpath: str,
    type: str,
    audit_year: int,
) -> dict:
    """上傳下任稽核委員附件"""
    # 先檢查是否已有紀錄
    existing_attachment = await check_next_committee_attachment_exists(
        next_committee_id=next_committee_id, type=type, audit_year=audit_year
    )
    logging.info(f"existing_attachment: {existing_attachment}")
    async with get_gql_client() as client:
        if existing_attachment:
            # 更新現有紀錄
            result = await client.execute(
                "app/committee/gql/update_next_committee_attachment.gql",
                {
                    "id": existing_attachment["id"],
                    "fname": fname,
                    "fpath": fpath,
                },
            )
            attachment = result.get("update_next_committee_attachment_by_pk")
        else:
            logging.info("create new attachment")
            # 新增紀錄
            result = await client.execute(
                "app/committee/gql/upload_next_committee_attachment.gql",
                {
                    "next_committee_id": next_committee_id,
                    "fname": fname,
                    "fpath": fpath,
                    "type": type,
                    "audit_year": audit_year,
                },
            )
            attachment = result.get("insert_next_committee_attachment_one")

    return attachment


async def get_next_committee_by_year(year: int) -> dict:
    """
    根據年份取得所有稽核委員詳細資料

    Args:
        year: 當年度

    Returns:
        取得對應年度的所有稽核委員
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/get_next_committee_by_year.gql",
                {"year": str(year)},
            )

        next_committees = resp.get("next_committees")
        if not next_committees:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Next committee not found"
            )

        return next_committees
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching next committee data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve next committee data",
        )


async def get_next_committee_attachment(
    next_committee_id: UUID,
    attachment_type: str,
    year: int | None = None,
) -> dict:
    """取得下任稽核委員最新的特定類型附件，可選擇指定年份"""
    try:
        variables = {
            "next_committee_id": str(next_committee_id),
            "type": attachment_type,
        }
        if year:
            variables["audit_year"] = year

        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/get_next_committee_attachment.gql",
                variables,
            )

        attachments = resp.get("next_committee_attachment", [])
        if not attachments:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No {attachment_type} attachment found for this committee",
            )

        return attachments[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching committee attachment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve attachment",
        )


async def export_committees(filter_params: dict) -> list[dict]:
    """
    Export committees with the specified filters.

    Args:
        filter_params: Dictionary containing GraphQL filter conditions

    Returns:
        List of committee data
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/export_committees.gql",
                {"where": filter_params},
            )

        committees = resp.get("committee", [])
        return committees
    except Exception as e:
        logger.error(f"Error exporting committees: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export committees data",
        )


async def export_next_committees(filter_params: dict) -> list[dict]:
    """
    Export next committees with the specified filters.

    Args:
        filter_params: Dictionary containing GraphQL filter conditions

    Returns:
        List of next committee data
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/export_next_committees.gql",
                {"where": filter_params},
            )

        next_committees = resp.get("next_committees", [])
        return next_committees
    except Exception as e:
        logger.error(f"Error exporting next committees: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export next committees data",
        )


async def check_authority_exists(authority_name: str) -> dict | None:
    """
    檢查機關是否存在

    Args:
        authority_name: 機關名稱

    Returns:
        機關資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_authority_exists.gql",
                {"authority_name": authority_name},
            )

        authorities = resp.get("authorities", [])
        return authorities[0] if authorities else None
    except Exception as e:
        logger.error(f"Error checking if authority exists: {e}")
        return None


async def check_phrase_by_type_exists(name: str, code: str) -> dict | None:
    """
    檢查特定類型的詞彙是否存在

    Args:
        name: 詞彙名稱
        code: 詞彙類型 (dimension, committee_type, diet_type)

    Returns:
        詞彙資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_phrase_exists.gql",
                {"name": name, "code": code},
            )

        phrases = resp.get("phrases", [])
        return phrases[0] if phrases else None
    except Exception as e:
        logger.error(f"Error checking if phrase exists: {e}")
        return None


async def check_clothes_size_exists(size: str) -> dict | None:
    """
    檢查衣服尺寸是否存在

    Args:
        size: 衣服尺寸

    Returns:
        尺寸資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_clothes_size_exists.gql",
                {"size": size},
            )

        sizes = resp.get("clothes_size", [])
        return sizes[0] if sizes else None
    except Exception as e:
        logger.error(f"Error checking if clothes size exists: {e}")
        return None


async def check_committee_name_email_exists(name: str, email: str) -> dict | None:
    """
    檢查委員是否已存在 (以姓名和電子郵件)

    Args:
        name: 委員姓名
        email: 委員電子郵件

    Returns:
        委員資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_committee_name_email_exists.gql",
                {"name": name, "email": email},
            )

        committees = resp.get("committee", [])
        return committees[0] if committees else None
    except Exception as e:
        logger.error(f"Error checking if committee exists: {e}")
        return None


async def check_next_committee_name_email_year_exists(
    name: str, email: str, year: int
) -> dict | None:
    """
    檢查年度委員是否已存在 (以姓名、電子郵件和年份)

    Args:
        name: 委員姓名
        email: 委員電子郵件
        year: 年份

    Returns:
        年度委員資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_next_committee_name_email_year_exists.gql",
                {"name": name, "email": email, "year": year},
            )

        next_committees = resp.get("next_committees", [])
        return next_committees[0] if next_committees else None
    except Exception as e:
        logger.error(f"Error checking if next committee exists: {e}")
        return None


async def insert_committee_data(data: dict) -> dict:
    """
    新增稽核委員資料

    Args:
        data: 稽核委員資料

    Returns:
        新增的稽核委員資料
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/insert_committee_data.gql",
                {"object": data},
            )

        return resp.get("insert_committee_one", {})
    except Exception as e:
        logger.error(f"Error inserting committee data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"無法新增稽核委員資料: {str(e)}",
        )


async def insert_next_committee_data(
    committee_data: dict, next_committee_data: dict
) -> dict:
    """
    新增年度稽核委員資料

    Args:
        data: 年度稽核委員資料

    Returns:
        新增的年度稽核委員資料
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/insert_committee_data.gql",
                {"object": committee_data},
            )
            resp = await client.execute(
                "app/committee/gql/insert_next_committee_data.gql",
                {"object": next_committee_data},
            )

        return resp.get("insert_next_committees_one", {})
    except Exception as e:
        logger.error(f"Error inserting next committee data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"無法新增年度稽核委員資料: {str(e)}",
        )


async def validate_and_import_committee_xlsx(file_bytes: bytes) -> dict:
    """
    驗證並匯入稽核委員 XLSX 資料

    Args:
        csv_content: XLSX 內容字串

    Returns:
        匯入結果
    """
    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}

    try:
        # 檢查所需欄位 (排除 ID 欄位)
        fields = [
            "機關名稱",
            "上級機關",
            "中央目的事業主管機關",
            "姓名",
            "聯絡電話",
            "手機號碼",
            "E-mail",
            "構面",
            "分類",
            "職稱",
            "專長領域",
            "稽核特殊表現",
            "備註",
            "車牌",
            "葷素",
            "衣服尺寸",
            "郵寄地址",
            "戶籍地址",
            "銀行帳戶",
            "領隊",
        ]

        required_fields = [
            "姓名",
            "手機號碼",
            "E-mail",
            "機關名稱",
            "構面",
            "分類",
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
                dimension = await check_phrase_by_type_exists(
                    get_cell("構面"), "dimension"
                )
                if not dimension:
                    error_messages.append(f"找不到構面: {get_cell('構面')}")
                    continue

            # 驗證分類存在
            committee_type = None
            if not error_messages and get_cell("分類"):
                committee_type = await check_phrase_by_type_exists(
                    get_cell("分類"), "committee_type"
                )
                if not committee_type:
                    error_messages.append(f"找不到分類: {get_cell('分類')}")

            # 驗證飲食偏好存在
            diet_type = None
            if not error_messages and get_cell("葷素"):
                diet_type = await check_phrase_by_type_exists(
                    get_cell("葷素"), "diet_type"
                )
                if not diet_type:
                    error_messages.append(f"找不到飲食偏好: {get_cell('葷素')}")

            # 驗證衣服尺寸存在
            clothes_size = None
            if not error_messages and get_cell("衣服尺寸"):
                clothes_size = await check_clothes_size_exists(get_cell("衣服尺寸"))
                if not clothes_size:
                    error_messages.append(f"找不到衣服尺寸: {get_cell('衣服尺寸')}")

            # 檢查委員是否已存在 (姓名和電子郵件)
            if not error_messages:
                existing_committee = await check_committee_name_email_exists(
                    get_cell("姓名"), get_cell("E-mail")
                )
                if existing_committee:
                    error_messages.append(
                        f"稽核委員 '{get_cell('姓名')}' (email: {get_cell('E-mail')}) 已存在，無法匯入"
                    )

            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            # 解析領隊狀態
            is_leader = True if get_cell("領隊") == "是" else False

            mobile_number = get_cell("手機號碼")
            if mobile_number and mobile_number.startswith("9"):
                mobile_number = "0" + mobile_number
            # 準備插入稽核委員資料
            committee_data = {
                "name": get_cell("姓名"),
                "phone_number": get_cell("聯絡電話"),
                "mobile_number": mobile_number,
                "email": get_cell("E-mail"),
                "job_title": get_cell("職稱"),
                "skill": get_cell("專長領域"),
                "special_feedback": get_cell("稽核特殊表現"),
                "comments": get_cell("備註"),
                "plate": get_cell("車牌"),
                "bank_account": get_cell("銀行帳戶"),
                "is_leader": is_leader,
                "authority_id": authority["id"],
            }

            # 設定關聯 ID
            if dimension:
                committee_data["dimension_id"] = dimension["id"]
            if committee_type:
                committee_data["committee_type_id"] = committee_type["id"]
            if diet_type:
                committee_data["diet_type_id"] = diet_type["id"]
            if clothes_size:
                committee_data["clothes_size_id"] = clothes_size["id"]

            # 處理地址
            # 這裡假設郵寄地址和戶籍地址的格式是完整的，需要根據實際情況調整
            if get_cell("郵寄地址"):
                # 這裡可以進一步解析地址為城市、區、道路等部分，如有需要
                committee_data["addr_city"] = get_cell("郵寄地址")
                committee_data["addr_dict"] = ""
                committee_data["addr_road"] = ""

            if get_cell("戶籍地址"):
                # 這裡可以進一步解析地址為城市、區、道路等部分，如有需要
                committee_data["origin_addr_city"] = get_cell("戶籍地址")
                committee_data["origin_addr_dict"] = ""
                committee_data["origin_addr_road"] = ""

            # 插入資料
            try:
                await insert_committee_data(committee_data)
                result["imported_count"] += 1
            except Exception as e:
                logger.error(f"Error inserting committee data: {e}")
                result["error_rows"].append(
                    {"row": row_number, "errors": [f"新增稽核委員失敗: {str(e)}"]}
                )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating and importing committee CSV: {e}")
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


async def validate_and_import_next_committee_xlsx(
    file_bytes: bytes, username: str
) -> dict:
    """
    驗證並匯入年度稽核委員 XLSX 資料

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
            "年度",
            "機關名稱",
            "上級機關",
            "中央目的事業主管機關",
            "姓名",
            "手機號碼",
            "E-mail",
            "構面",
            "分類",
            "職稱",
            "稽核特殊表現",
            "備註",
            "車牌",
            "葷素",
            "銀行帳戶",
            "意願",
            "AI推薦",
            "入選",
        ]
        required_fields = [
            "姓名",
            "手機號碼",
            "機關名稱",
            "年度",
            "職稱",
            "構面",
            "分類",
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
                dimension = await check_phrase_by_type_exists(
                    get_cell("構面"), "dimension"
                )
                if not dimension:
                    error_messages.append(f"找不到構面: {get_cell('構面')}")
                    continue

            # 驗證分類存在
            committee_type = None
            if not error_messages and get_cell("分類"):
                committee_type = await check_phrase_by_type_exists(
                    get_cell("分類"), "committee_type"
                )
                if not committee_type:
                    error_messages.append(f"找不到分類: {get_cell('分類')}")

            # 驗證飲食偏好存在
            diet_type = None
            if not error_messages and get_cell("葷素"):
                diet_type = await check_phrase_by_type_exists(
                    get_cell("葷素"), "diet_type"
                )
                if not diet_type:
                    error_messages.append(f"找不到飲食偏好: {get_cell('葷素')}")

            # 嘗試解析年度
            year = None
            if not error_messages and get_cell("年度"):
                try:
                    year = int(get_cell("年度"))
                except ValueError:
                    error_messages.append(f"年度必須是數字: {get_cell('年度')}")

            # 檢查年度委員是否已存在 (姓名、電子郵件和年份)
            if not error_messages and year:
                existing_committee = await check_next_committee_name_email_year_exists(
                    get_cell("姓名"), get_cell("E-mail"), year
                )
                if existing_committee:
                    error_messages.append(
                        f"年度稽核委員 '{get_cell('姓名')}' (email: {get_cell('E-mail')}, 年度: {year}) 已存在，無法匯入"
                    )

            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            # 解析布林值欄位
            is_agree = True if get_cell("意願") == "是" else False
            is_ai_recommend = True if get_cell("AI推薦") == "是" else False
            is_selected = True if get_cell("入選") == "是" else False
            mobile_number = get_cell("手機號碼")
            if mobile_number and mobile_number.startswith("9"):
                mobile_number = "0" + mobile_number
            # 準備插入年度稽核委員資料
            next_committee_data = {
                "year": year,
                "name": get_cell("姓名"),
                "mobile_number": mobile_number,
                "email": get_cell("E-mail"),
                "job_title": get_cell("職稱"),
                "special_feedback": get_cell("稽核特殊表現"),
                "comments": get_cell("備註"),
                "plate": get_cell("車牌"),
                "bank_account": get_cell("銀行帳戶"),
                "is_ai_recommend": is_ai_recommend,
                "authority_id": authority["id"],
                "updated_by": username,
                "is_agree": is_agree,
                "is_selected": is_selected,
            }

            # 設定關聯 ID
            if dimension:
                next_committee_data["dimension_id"] = dimension["id"]
            if committee_type:
                next_committee_data["committee_type_id"] = committee_type["id"]
            if diet_type:
                next_committee_data["diet_type_id"] = diet_type["id"]

            committee_data = copy.deepcopy(next_committee_data)
            for key in [
                "year",
                "updated_by",
                "is_ai_recommend",
                "is_agree",
                "is_selected",
            ]:
                committee_data.pop(key, None)
            committee_id = uuid4()
            committee_data["id"] = committee_id
            next_committee_data["committee_id"] = committee_id

            # 插入資料
            try:
                await insert_next_committee_data(committee_data, next_committee_data)
                result["imported_count"] += 1
            except Exception as e:
                logger.error(f"Error inserting next committee data: {e}")
                result["error_rows"].append(
                    {"row": row_number, "errors": [f"新增年度稽核委員失敗: {str(e)}"]}
                )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating and importing next committee CSV: {e}")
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
