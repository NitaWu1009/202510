from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_current_year
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .resources import validate_and_import_checklist_xlsx
from .schema import ChecklistImportResult

router = APIRouter()
security = HTTPBearer()


@router.get(
    "/export",
    name="checklist: export",
)
async def export_checklist(
    keyword: str = None,
    year: int = None,
    file_type: FileType = FileType.xlsx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出查檢表"""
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
            "app/checklist/gql/get_checklist.gql",
            {"where": search_query},
        )
        data = resp["checklist"]
    # write excel
    table_title = [
        "文件名稱",
        "類型",
    ]

    table_data = [[d["name"], d["phrase"]["name"]] for d in data]
    byte_file = generate_file_with_table(
        file_type, "查檢表列表搜尋結果", table_title, table_data, username=user.username
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"查檢表列表搜尋結果{file_type}")
        )
    }
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_CHECKLIST_EXPORT,
        data={"keyword": keyword, "file_type": file_type, "year": year},
    )
    return StreamingResponse(byte_file, headers=headers)


@router.post(
    "/import",
    name="checklist: import checklist from XLSX",
    response_model=ChecklistImportResult,
)
async def import_check_list_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入查檢表

    將 XLSX 檔案中的查檢表資料匯入資料庫，並回傳匯入結果


    Returns:
        匯入結果，包含成功匯入的查檢表數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # 驗證權限
    user = await check_user_perm(["audit-doc-management-all-all"], credentials)
    try:
        try:
            contents = await file.read()
            result = await validate_and_import_checklist_xlsx(contents)
        except HTTPException:
            raise
        except Exception as e:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
            )
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
        )
        if result["error_rows"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ChecklistImportResult(
                    error_rows=result["error_rows"],
                ).model_dump(),
            )
        return ChecklistImportResult(
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        await insert_logs_to_db(user.id, user.username, LogCode.AUDIT_CHECKLIST_IMPORT)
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
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_CHECKLIST_IMPORT,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )
