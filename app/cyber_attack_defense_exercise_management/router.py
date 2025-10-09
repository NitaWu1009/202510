import logging
from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .schema import (
    CreateCyberAttackDefenseExerciseManagementResponse,
    CyberAttackDefenseExerciseImportResult,
    DeleteCyberAttackDefenseExerciseManagementResponse,
    EditCyberAttackDefenseExerciseManagementResponse,
    HasuraCreateCyberAttackDefenseExerciseManagementInput,
    HasuraDeleteCyberAttackDefenseExerciseManagementInput,
    HasuraEditCyberAttackDefenseExerciseManagementInput,
    PostCreateCyberAttackDefenseExerciseManagementInput,
    PostDeleteCyberAttackDefenseExerciseManagementInput,
    PostEditCyberAttackDefenseExerciseManagementInput,
)
from .services import (
    export_cyber_attack_defense_exercise_management,
    validate_and_import_cyber_attack_defense_exercise_xlsx,
)
from .services.cyber_attack_defense_exercise import (
    create_exercise_management_with_children,
    delete_exercise_management_and_subtables,
)

router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


@router.post(
    "",
    name="cyber attack defense exercise management:create cyber attack defense exercise management",
    response_model=CreateCyberAttackDefenseExerciseManagementResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_cyber_attack_defense_exercise_management(
    req: HasuraCreateCyberAttackDefenseExerciseManagementInput,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CreateCyberAttackDefenseExerciseManagementResponse:
    """建立網路攻擊防禦演練管理
    - req: 請求資料
    - _: 驗證 Hasura Token
    - return: 建立成功的回應資料
    - raise HTTPException: 如果驗證失敗或資料不正確，則拋出 HTTP 例外
    - raise HTTPException: 如果內部伺服器錯誤，則拋出 HTTP 例外
    """
    user = await check_user_perm(
        ["cyber-attack-defense-exercise-management-all-all"], credentials
    )
    try:
        input_data = PostCreateCyberAttackDefenseExerciseManagementInput.model_validate(
            req.input
        )
        if not input_data.authorities:
            raise HTTPException(status_code=400, detail="請提供至少一個 authorities")

        # 建立網路攻擊防禦演練管理及其子表資料
        async with get_gql_client() as client:
            await create_exercise_management_with_children(input_data, client)

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.CYBER_ATTACK_MANAGEMENT_ADD,
            data={"username": user.username},
        )

        return CreateCyberAttackDefenseExerciseManagementResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="建立成功",
        )
    except Exception as e:
        logger.error(f"建立網路攻擊防禦演練管理失敗: {e}")
        raise HTTPException(status_code=500, detail="內部伺服器錯誤")


@router.post(
    "/edit",
    name="cyber attack defense exercise management:edit cyber attack defense exercise management",
    response_model=EditCyberAttackDefenseExerciseManagementResponse,
    status_code=status.HTTP_201_CREATED,
)
async def edit_cyber_attack_defense_exercise_management(
    req: HasuraEditCyberAttackDefenseExerciseManagementInput,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> EditCyberAttackDefenseExerciseManagementResponse:
    """
    編輯網路攻擊防禦演練管理的填寫起訖日期。

    - `req`: 包含要更新的 ID 及欄位資料
    - `return`: 更新後的資料
    - `raise`: HTTP 例外
    """
    user = await check_user_perm(
        ["cyber-attack-defense-exercise-management-all-all"], credentials
    )
    try:
        input_data = PostEditCyberAttackDefenseExerciseManagementInput.model_validate(
            req.input
        )

        if not input_data.id:
            raise HTTPException(status_code=400, detail="請提供 id")

        async with get_gql_client() as client:
            result = await client.execute(
                "app/cyber_attack_defense_exercise_management/gql/edit_cyber_attack_defense_exercise_management.gql",
                {
                    "id": input_data.id,
                    "fill_start_date": input_data.fill_start_date,
                    "fill_end_date": input_data.fill_end_date,
                },
            )

        updated = result.get("update_cyber_attack_defense_exercise_management_by_pk")
        if not updated:
            raise HTTPException(status_code=404, detail="查無此資料")

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.CYBER_ATTACK_MANAGEMENT_EDIT,
            data={"username": user.username},
        )

        return EditCyberAttackDefenseExerciseManagementResponse(
            system_msg_code=status.HTTP_204_NO_CONTENT,
            system_msg="更新成功",
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"編輯失敗: {str(e)}")


@router.delete(
    "",
    name="cyber attack defense exercise management:delete cyber attack defense exercise management",
    status_code=status.HTTP_201_CREATED,
    response_model=DeleteCyberAttackDefenseExerciseManagementResponse,
)
async def delete_cyber_attack_defense_exercises_management(
    req: HasuraDeleteCyberAttackDefenseExerciseManagementInput,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> DeleteCyberAttackDefenseExerciseManagementResponse:
    """
    刪除網路攻擊防禦演練管理。

    - `req`: 包含要刪除的 ID 或 ID 列表
    - `return`: 刪除成功的回應資料
    - `raise`: HTTP 例外
    """
    user = await check_user_perm(
        ["cyber-attack-defense-exercise-management-all-all"], credentials
    )
    try:
        input_data = PostDeleteCyberAttackDefenseExerciseManagementInput.model_validate(
            req.input
        )

        async with get_gql_client() as client:
            await delete_exercise_management_and_subtables(input_data, client)

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.CYBER_ATTACK_MANAGEMENT_DELETE,
            data={"username": user.username},
        )

        return DeleteCyberAttackDefenseExerciseManagementResponse(
            system_msg_code=status.HTTP_204_NO_CONTENT,
            system_msg="刪除成功",
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"刪除失敗: {str(e)}")


@router.post(
    "/import",
    name="cyber attack defense exercise management: import from XLSX",
    response_model=CyberAttackDefenseExerciseImportResult,
)
async def import_cyber_attack_defense_exercises_from_xlsx(
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入網路攻防演練管理

    將 XLSX 檔案中的網路攻防演練管理資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位，標示「必填」者不可為空值：
    - ID：系統用勿刪，若為新增資料則為空白
    - 稽核日期：必填，民國年格式(如:114-01-01)
    - 機關名稱：必填
    - 填寫日期-起：必填，民國年格式(如:114-01-01)
    - 填寫日期-迄：必填，民國年格式(如:114-06-30)
    - 演練類型：必填，實兵演練+社交工程演練 或 實兵演練
    - 寄信時間：非必填，格式如:114-04-07 13:00
    - 填寫狀態：非必填，已完成/填寫中
    - 審核狀態：非必填
    - 最後送審時間：非必填，格式如:114-04-02 13:50
    - 逾期：非必填
    - 刪除：要刪除輸入Y

    Returns:
        匯入結果，包含成功匯入的資料數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    user = await check_user_perm(
        ["cyber-attack-defense-exercise-management-all-all"], credentials
    )
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        contents = await file.read()
        result = await validate_and_import_cyber_attack_defense_exercise_xlsx(
            contents, user.username
        )

        if result["error_rows"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=CyberAttackDefenseExerciseImportResult(
                    imported_count=result["imported_count"],
                    total_rows=result["total_rows"],
                    error_rows=result["error_rows"],
                ).model_dump(),
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.CYBER_ATTACK_MANAGEMENT_IMPORT,
            data={"username": user.username},
        )

        return CyberAttackDefenseExerciseImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("匯入網路攻防演練管理失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯入失敗: {str(e)}",
        )


@router.get(
    "/export",
    name="cyber attack defense exercise management: export to various formats",
)
async def export_cyber_attack_defense_exercises(
    file_type: FileType = FileType.xlsx,
    year: int = None,
    authority_name: str = None,
    type_name: str = None,
    mail_sent: bool = None,
    fill_status: bool = None,
    exercise_type: int = None,
    keyword: str = None,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    匯出網路攻防演練管理資料為各種格式檔案

    Args:
        file_type: 匯出檔案格式 (xlsx, csv, pdf, docx, odt, ods)
        year: 要匯出的年度，不指定則匯出所有年度
        authority_name: 機關名稱篩選
        type_name: 機關別篩選
        mail_sent: 是否已寄信篩選
        fill_status: 填寫狀態篩選
        exercise_type: 演練類型篩選 (0-實兵演練+社交工程演練 1-實兵演練)
        keyword: 關鍵字模糊搜尋（搜尋機關名稱、機關別等欄位）

    Returns:
        指定格式檔案的串流回應
    """
    user = await check_user_perm(
        ["cyber-attack-defense-exercise-management-all-all"], credentials
    )
    try:
        file_buffer = await export_cyber_attack_defense_exercise_management(
            year=year,
            authority_name=authority_name,
            type_name=type_name,
            mail_sent=mail_sent,
            fill_status=fill_status,
            exercise_type=exercise_type,
            keyword=keyword,
            file_type=file_type,
        )

        # 產生檔案名稱
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"網路攻防演練管理_{timestamp}{file_type.value}"
        encoded_filename = quote(filename)

        # 取得對應的媒體類型
        media_type = get_media_type_for_file_type(file_type)

        headers = {
            "Content-Disposition": f"attachment; filename={encoded_filename}",
            "Content-Type": media_type,
        }

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.CYBER_ATTACK_MANAGEMENT_EXPORT,
            data={"username": user.username},
        )

        return StreamingResponse(
            iter([file_buffer.getvalue()]),
            media_type=media_type,
            headers=headers,
        )

    except Exception as e:
        logger.exception("匯出網路攻防演練管理失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯出失敗: {str(e)}",
        )
