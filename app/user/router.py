import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.helper.hasura import HasuraException
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .resources import validate_and_import_user_xlsx
from .schema import UpdateUserIsActiveReq, UserImportResult, UserIsActive

router = APIRouter()
security = HTTPBearer()


@router.put("/{user_id}/is_active", name="user: is_active", response_model=UserIsActive)
async def hasura_update_user_is_active(
    req: UpdateUserIsActiveReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UserIsActive:
    """啟用/禁用使用者"""

    # check perm
    await check_user_perm(["user-management-all-all"], credentials)

    # get update user
    updated_user_id = req.session_variables.user_id
    async with get_gql_client() as c:
        result = await c.execute(
            "app/oidc/gql/get_user_by_id.gql", {"id": updated_user_id}
        )
        if not result:
            raise HasuraException(status_code=400, message="取得操作使用者失敗")

    # get target user
    async with get_gql_client() as c:
        result = await c.execute(
            "app/oidc/gql/get_user_by_id.gql", {"id": req.input.user_id}
        )
        if not result:
            raise HasuraException(status_code=400, message="取得使用者失敗")
    is_active = result["user_by_pk"]["is_active"]

    # update is_actice of target user
    async with get_gql_client() as c:
        result = await c.execute(
            "app/user/gql/update_is_active_by_uid.gql",
            {"id": req.input.user_id, "is_active": not is_active},
        )

    # TODO log
    # update pwd of XX (req.input.user_id) by updated_user_id
    return UserIsActive(**result["update_user_by_pk"])


@router.get(
    "/export",
    name="user: export",
)
async def export_users(
    keyword: str = None,
    role_id: str = None,
    is_active: bool = None,
    file_type: FileType = FileType.xlsx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出使用者"""
    # check perm
    user = await check_user_perm(["user-management-all-all"], credentials)
    search_query = {}

    if keyword:
        search_query.update(
            {"authority": {"authority_name": {"_ilike": f"%{keyword}%"}}}
        )
    if role_id:
        search_query.update({"user_roles": {"role_id": {"_eq": role_id}}})
    if is_active:
        search_query.update({"is_active": {"_eq": is_active}})

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/user/gql/get_user_by_condition.gql",
            {"where": search_query},
        )
        data = resp["user"]
    # write excel
    table_title = [
        "ID",
        "機關",
        "帳號角色",
        "名稱",
        "帳號",
        "使用狀態",
    ]

    table_data = [
        [
            d["id"],
            d["authority"]["authority_name"] if d["authority"] else None,
            (d["user_roles"][0]["role"]["label"] if d["user_roles"] else None),
            (d["nickname"]),
            (d["username"]),
            "開啟" if d["is_active"] else "未開啟",
        ]
        for d in data
    ]
    byte_file = generate_file_with_table(
        file_type, "使用者列表搜尋結果", table_title, table_data, username=user.username
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"使用者列表搜尋結果{file_type}")
        )
    }
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.USER_EXPORT,
        extra_text="匯出成功",
    )
    return StreamingResponse(byte_file, headers=headers)


@router.post(
    "/import",
    name="user: import user from XLSX",
    response_model=UserImportResult,
)
async def import_users_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入使用者

    將 XLSX 檔案中的使用者資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位，標示「必填」者不可為空值：
    - ID：系統用欄位，若為新增資料請留空（非必填）
    - 機關：必填
    - 帳號角色：必填
    - 名稱：必填
    - 帳號：必填
    - 密碼：必填
    - 使用狀態：必填

    Returns:
        匯入結果，包含成功匯入的使用者數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # 驗證權限
    user = await check_user_perm(["user-management-all-all"], credentials)
    username = user.username
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        try:
            contents = await file.read()
            result = await validate_and_import_user_xlsx(contents, username)
        except Exception as e:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.USER_IMPORT,
                extra_text="匯入失敗",
            )
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.USER_IMPORT,
            extra_text="匯入成功",
        )
        if result["error_rows"]:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.USER_IMPORT,
                extra_text="匯入失敗",
                data={"import_result": result},
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=UserImportResult(
                    imported_count=result["imported_count"],
                    total_rows=result["total_rows"],
                    error_rows=result["error_rows"],
                ).model_dump(),
            )
        return UserImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.USER_IMPORT,
            extra_text="匯入失敗",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
    except HTTPException:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.USER_IMPORT,
            extra_text="匯入失敗",
        )
        raise
    except Exception as e:
        logging.error(f"Error importing next committees from XLSX: {e}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.USER_IMPORT,
            extra_text="匯入失敗",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )
