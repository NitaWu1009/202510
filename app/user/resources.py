import logging
from tempfile import SpooledTemporaryFile
from typing import List
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from openpyxl import load_workbook

from app.committee.committee_graphql import check_authority_exists
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import is_valid_email
from app.oidc.resources import (
    get_hashed_password,
    is_password_verify,
    is_username_exist,
)

from .schema import PWD_DUPLICATED_LIMIT

logger = logging.getLogger(__name__)


async def reset_pwd(id: UUID, hashed_password: str, recent_password: List[str]):
    """更新目前密碼及歷史密碼"""

    if len(recent_password) == PWD_DUPLICATED_LIMIT:
        del recent_password[0]
    recent_password.append(hashed_password)
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/user/gql/update_pwd_recent_pwd.gql",
            {
                "id": str(id),
                "hashed_password": hashed_password,
                "recent_password": recent_password,
            },
        )
    return resp["update_user_by_pk"]


async def check_role_exists(label: str):
    """檢查角色是否存在
    Args:
        label: 角色名稱

    Returns:
        角色，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/role/gql/get_role_by_label.gql",
                {"label": label},
            )

        roles = resp.get("role", [])
        return roles[0] if roles else None
    except Exception as e:
        logger.error(f"Error checking if role exists: {e}")
        return None


async def validate_and_import_user_xlsx(file_bytes: bytes, username: str) -> dict:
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
            "機關",
            "帳號角色",
            "名稱",
            "帳號",
            "密碼",
            "使用狀態",
        ]
        required_fields = [
            "機關",
            "帳號角色",
            "名稱",
            "帳號",
            "密碼",
            "使用狀態",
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
        row_number, users, user_roles = 0, [], []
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

            # 驗證受稽機關存在
            authority = await check_authority_exists(get_cell("機關"))
            if not authority:
                error_messages.append(f"找不到機構: {get_cell('機關')}")
            # 驗證角色
            role = await check_role_exists(get_cell("帳號角色"))
            if not role:
                error_messages.append(f"找不到帳號角色: {get_cell('帳號角色')}")

            # 解析布林值欄位
            is_active = True if get_cell("使用狀態") == "開啟" else False
            if not get_cell("密碼") or not is_password_verify(get_cell("密碼")):
                error_messages.append(
                    f"密碼需符合規則中任三種: 至少8個字元、包含數字、包含大寫字元、包含小寫字元、包含特殊字元: {get_cell('密碼')}"
                )

            hashed_password = (
                await get_hashed_password(get_cell("密碼"))
                if get_cell("密碼")
                else None
            )
            if not hashed_password:
                error_messages.append(f"找不到密碼: {get_cell('密碼')}")
            if not get_cell("帳號") or not is_valid_email(get_cell("帳號")):
                error_messages.append(f"帳號不符合信箱格式: {get_cell('帳號')}")

            user_id = get_cell("ID")
            username = get_cell("帳號")
            if not user_id and is_username_exist(username):
                error_messages.append(f"帳號已存在: {get_cell('帳號')}")
            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            if user_id:
                user = {
                    "id": user_id,
                    "authority_id": authority["id"],
                    "nickname": get_cell("名稱"),
                    "username": "",
                    "email": "",
                    "hashed_password": hashed_password,
                    "is_active": is_active,
                }
            else:
                user_id = uuid4()
                user = {
                    "id": user_id,
                    "authority_id": authority["id"],
                    "nickname": get_cell("名稱"),
                    "username": username,
                    "email": username,
                    "hashed_password": hashed_password,
                    "is_active": is_active,
                }
            user_role = {"user_id": user_id, "role_id": role["id"]}
            users.append(user)
            user_roles.append(user_role)
        if not result["error_rows"]:
            async with get_gql_client() as client:
                await client.execute(
                    "app/user/gql/upsert_user_and_user_roles.gql",
                    {
                        "user_roles": user_roles,
                        "user_ids": [user["id"] for user in users],
                        "users": users,
                    },
                )
                result["imported_count"] = len(users)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating and importing audit sessions XLSX: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )

    return result
