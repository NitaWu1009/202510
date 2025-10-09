"""
Audit Session notification mail Attachment Module

Handles file uploading and downloading for audit session notification mail attachments.
"""

import logging
import math
from datetime import date, datetime
from tempfile import SpooledTemporaryFile
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from openpyxl import load_workbook

from app.committee.committee_graphql import check_authority_exists
from app.core.config import SOCIAL_ENGINEERING_EXERCISES_DIR
from app.helper.graphql.client import get_flexible_gql_client, get_gql_client
from app.helper.utlis import get_current_year, parse_date_auto
from app.utils.authority_service import get_authority_by_id
from app.utils.auto_generate_gql_service import generate_get_query

from ..schema import (
    CreateSocialEngineeeringExerciseManagementData,
    GetSocialEngineeringExercisesResponse,
    SocialEngineeringExerciseFillCountAchieved,
    SocialEngineeringExerciseManagement,
    SocialEngineeringExerciseManagementResponse,
    ValidateUUID,
)

logger = logging.getLogger(__name__)


async def get_prepare_social_engineering_exercise_service(
    authority_id: UUID, fill_start_date: date, fill_end_date: date, fill_count: int
) -> CreateSocialEngineeeringExerciseManagementData:
    """建立社交工程演練，所需的參數"""
    authority_resp = await get_authority_by_id(authority_id)
    authority_type = authority_resp.get("authority_type")
    authority_name = authority_resp.get("authority_name")
    current_year = get_current_year()

    return {
        "social_engineering_year": current_year,
        "authority_id": authority_id,
        "authority_type": authority_type,
        "authority_name": authority_name,
        "expected_fill_count": fill_count,
        "fill_start_date": fill_start_date,
        "fill_end_date": fill_end_date,
    }


async def create_social_engineering_exercises_management_service(
    objects: list,
) -> dict:
    """建立社交工程演練"""

    async with get_gql_client() as c:
        create_social_engineering_exercises_resp = await c.execute(
            "app/social_engineering_exercise/gql/create_social_engineering_exercise_managements.gql",
            {"objects": objects},
        )

    create_social_engineering_exercises = create_social_engineering_exercises_resp.get(
        "insert_social_engineering_exercise_management"
    )

    return create_social_engineering_exercises


async def get_social_engineering_exercises_detail_service(
    social_engineering_exercise_management_id: UUID,
) -> GetSocialEngineeringExercisesResponse:
    """獲取社交工程演練資料"""

    async with get_gql_client() as c:
        get_social_engineering_exercises_resp = await c.execute(
            "app/social_engineering_exercise/gql/get_social_engineering_exercises_by_social_engineering_exercise_management_id.gql",
            {
                "social_engineering_exercise_management_id": social_engineering_exercise_management_id
            },
        )

    get_social_engineering_exercises = get_social_engineering_exercises_resp.get(
        "social_engineering_exercise"
    )

    return get_social_engineering_exercises


async def create_social_engineering_exercise_service(
    social_engineering_exercise_management_id: UUID,
    is_completed: bool,
    social_engineering_exercise_attachment_id: UUID | None = None,
    exercise_overview: str | None = None,
    social_engineering_exercise_start_date: date | None = None,
    social_engineering_exercise_end_date: date | None = None,
    exercise_criteria: bool | None = None,
    group_a_count: int | None = None,
    group_b_count: int | None = None,
    group_c_count: int | None = None,
    group_d_count: int | None = None,
    exercise_review: str | None = None,
    exercise_additional_suggestion: str | None = None,
    exercise_attachment_description: str | None = None,
    editor_type: str | None = None,
    editor_id: UUID | None = None,
    id: UUID | None = None,
    file: UploadFile | None = None,
) -> None:
    """建立或更新社交工程演練
    Args:
        social_engineering_exercise_management_id(UUID): 社交工程演練管理的 ID。
        fill_status(bool): 填寫狀態,True 表示已填寫,False 表示未填寫。
        social_engineering_exercise_attachment_id(UUID | None): 社交工程演練附件的 ID,預設為 None。
        exercise_overview(str | None): 演練概述，預設為 None。
        social_engineering_exercise_start_date(date | None): 社交工程演練開始日期，預設為 None。
        social_engineering_exercise_end_date(date | None): 社交工程演練結束日期，預設為 None。
        exercise_criteria(bool | None): 演練標準，預設為 None,true-郵件內有連結或檔案,false-郵件內無連結或檔案。
        group_a_count(int | None): 主管機關暨所屬機關之總人數，預設為 None。
        group_b_count(int | None): 機關參演人員數量，預設為 None。
        group_c_count(int | None): 開啟惡意郵件人員，預設為 None。
        group_d_count(int | None): 點閱郵件內連結或檔案人員，預設為 None。
        exercise_review(str | None): 作業檢討，預設為 None。
        exercise_additional_suggestion(str | None): 其他建議事項，預設為 None。
        exercise_attachment_description(str | None): 說明附件內容，預設為 None。
        editor_type(str | None): 編輯人類型，預設為 None。
        editor_id(UUID | None): 編輯人id，預設為 None。
        id(UUID | None): 社交工程演練附件的 ID,預設為 None。
        file: UploadFile | None None,
    Returns:
        statusCode 201 Created and return None
    Raises:
        HTTPException: 如果處理過程中發生錯誤，將返回 500 狀態碼。
    """
    social_engineering_exercise_object = {
        "social_engineering_exercise_management_id": social_engineering_exercise_management_id,
        "fill_status": is_completed,
        "social_engineering_exercise_attachment_id": social_engineering_exercise_attachment_id,
        "exercise_overview": exercise_overview,
        "social_engineering_exercise_start_date": social_engineering_exercise_start_date,
        "social_engineering_exercise_end_date": social_engineering_exercise_end_date,
        "exercise_criteria": exercise_criteria,
        "group_a_count": group_a_count,
        "group_b_count": group_b_count,
        "group_c_count": group_c_count,
        "group_d_count": group_d_count,
        "exercise_review": exercise_review,
        "exercise_additional_suggestion": exercise_additional_suggestion,
        "exercise_attachment_description": exercise_attachment_description,
        "editor_type": editor_type,
        "editor_id": editor_id,
    }
    if id:
        social_engineering_exercise_object["id"] = id
    async with get_gql_client() as c:
        upsert_social_engineering_exercise_resp = await c.execute(
            "app/social_engineering_exercise/gql/upsert_social_engineering_exercise.gql",
            {"objects": [social_engineering_exercise_object]},
        )

    upsert_social_engineering_exercise = upsert_social_engineering_exercise_resp.get(
        "insert_social_engineering_exercise"
    )
    id = upsert_social_engineering_exercise.get("returning")[0].get("id")
    if file:
        fname = None
        fpath = None
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="僅接受 .pdf 檔案")
        # 不使用 timestamp，直接以 ID 當路徑
        storage_dir = SOCIAL_ENGINEERING_EXERCISES_DIR / str(id)
        storage_dir.mkdir(parents=True, exist_ok=True)
        saved_path = storage_dir / file.filename
        with open(saved_path, "wb") as f:
            f.write(await file.read())

        fname = file.filename
        fpath = saved_path.relative_to(SOCIAL_ENGINEERING_EXERCISES_DIR).as_posix()
        social_engineering_exercise_attachment_object = {
            "fname": fname,
            "fpath": fpath,
            "social_engineering_exercise_id": id,
        }
        if social_engineering_exercise_attachment_id:
            social_engineering_exercise_attachment_object["id"] = (
                social_engineering_exercise_attachment_id
            )
        async with get_gql_client() as c:
            await c.execute(
                "app/social_engineering_exercise/gql/upsert_social_engineering_exercise_attachment.gql",
                {"objects": [social_engineering_exercise_attachment_object]},
            )
    if is_completed:
        # 確認應填數量等於實際填寫數量
        is_social_engineering_exercise_fill_count_achieved_resp = (
            await is_social_engineering_exercise_fill_count_achieved(
                social_engineering_exercise_management_id
            )
        )
        # 更新社交工程演練管理的填寫狀態
        async with get_gql_client() as c:
            await c.execute(
                "app/social_engineering_exercise/gql/update_social_engineering_exercise_management_by_id.gql",
                {
                    "id": social_engineering_exercise_management_id,
                    "set": {
                        "is_fully_completed": is_social_engineering_exercise_fill_count_achieved_resp.get(
                            "is_fill_count_achieved"
                        ),
                        "actual_fill_count": is_social_engineering_exercise_fill_count_achieved_resp.get(
                            "actual_fill_count"
                        ),
                    },
                },
            )

    return None


async def is_social_engineering_exercise_fill_count_achieved(
    social_engineering_exercise_management_id: UUID,
) -> SocialEngineeringExerciseFillCountAchieved:
    """獲取社交工程演練管理資料"""
    expected_fill_count = 0
    async with get_gql_client() as c:
        social_engineering_exercise_management_resp = await c.execute(
            "app/social_engineering_exercise/gql/get_social_engineering_exercise_excepted_actual_fill_count_by_id.gql",
            {"id": social_engineering_exercise_management_id},
        )

    social_engineering_exercise_management = (
        social_engineering_exercise_management_resp.get(
            "social_engineering_exercise_management"
        )
    )
    if social_engineering_exercise_management:
        expected_fill_count = social_engineering_exercise_management[0].get(
            "expected_fill_count", 0
        )
    social_engineering_exercises = social_engineering_exercise_management_resp.get(
        "social_engineering_exercise"
    )

    return {
        "is_fill_count_achieved": len(social_engineering_exercises)
        == expected_fill_count,
        "expected_fill_count": expected_fill_count,
        "actual_fill_count": len(social_engineering_exercises),
    }


async def get_social_engineering_exercise_service(
    social_engineering_exercise_id: UUID,
) -> GetSocialEngineeringExercisesResponse:
    """獲取社交工程演練資料"""
    async with get_gql_client() as c:
        get_social_engineering_exercises_resp = await c.execute(
            "app/social_engineering_exercise/gql/get_social_engineering_exercise_by_id.gql",
            {"id": social_engineering_exercise_id},
        )

    get_social_engineering_exercises = get_social_engineering_exercises_resp.get(
        "social_engineering_exercise"
    )

    return get_social_engineering_exercises


async def delete_social_engineering_exercise_service(
    id: UUID,
    social_engineering_exercise_management_id: UUID,
) -> None:
    """刪除社交工程演練資料"""
    async with get_gql_client() as c:
        delete_social_engineering_exercise_resp = await c.execute(
            "app/social_engineering_exercise/gql/delete_social_engineering_exercise.gql",
            {"id": id},
        )

    if not delete_social_engineering_exercise_resp.get(
        "update_social_engineering_exercise_by_pk"
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="社交工程演練資料不存在",
        )
    is_social_engineering_exercise_fill_count_achieved_resp = (
        await is_social_engineering_exercise_fill_count_achieved(
            social_engineering_exercise_management_id
        )
    )
    # 更新社交工程演練管理的填寫狀態及填寫次數
    async with get_gql_client() as c:
        await c.execute(
            "app/social_engineering_exercise/gql/update_social_engineering_exercise_management_by_id.gql",
            {
                "id": social_engineering_exercise_management_id,
                "set": {
                    "is_fully_completed": is_social_engineering_exercise_fill_count_achieved_resp.get(
                        "is_fill_count_achieved"
                    ),
                    "actual_fill_count": is_social_engineering_exercise_fill_count_achieved_resp.get(
                        "actual_fill_count"
                    ),
                },
            },
        )


async def generate_social_engineering_exercise_attachments_query_string() -> str:
    """
    程式碼產出query social_engineering_exercise_attachments gql
    """
    query_str = generate_get_query(
        table="social_engineering_exercise_attachments",
        fields=[
            "id",
            "social_engineering_exercise_id",
            "fname",
            "fpath",
        ],
    )

    return query_str


async def get_social_engineering_exercise_attachment_items_service(
    id: UUID,
) -> list[dict]:
    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_social_engineering_exercise_attachments_query_string()

    async with get_flexible_gql_client() as client:
        social_engineering_exercise_attachment_items_resp = await client.execute(
            query_str, {"where": variables}
        )

    return social_engineering_exercise_attachment_items_resp.get(
        "social_engineering_exercise_attachments"
    )


async def validate_and_import_social_engineering_exercise_managements_xlsx(
    file_bytes: bytes, username: str
) -> dict:
    """
    驗證並匯入社交工程演練管理資料 XLSX 資料

    Args:
        file_bytes: XLSX bytes file
        username: 執行匯入的用戶名稱

    Returns:
        匯入結果
    """

    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}
    logger.info(f"開始匯入社交工程演練管理資料，操作者: {username}")

    try:
        # 檢查所需欄位 (排除 ID 欄位)
        fields = [
            "ID",
            "稽核日期",
            "機關名稱",
            "填寫日期",
            "填寫次數",
            "寄信時間",
            "最後填寫日期",
            "已填次數",
            "本年度填報標準",
            "刪除",
        ]
        required_fields = [
            "稽核日期",
            "填寫日期",
            "填寫次數",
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
        row_number = 0
        management_objects = []
        update_objects = []  # 用於更新現有記錄
        idx = headers.index("稽核日期")  # 找到「稽核日期」欄位的位置
        filtered_rows = [
            r
            for r in rows[1:]  # 跳過表頭
            if r and len(r) > idx and r[idx] not in (None, "")
        ]
        for row_number, row in enumerate(filtered_rows, 2):
            result["total_rows"] += 1

            # 基本欄位驗證 or 欄位對應的表資訊驗證
            error_messages = []

            def get_cell(field):
                idx = header_index[field]
                return str(row[idx]).strip() if row[idx] is not None else ""

            # 解析寄信時間
            def parse_roc_datetime(datetime_str):
                """解析民國年日期時間格式，例如: 114-04-07 13:00 -> 2025-04-07 13:00:00"""
                if not datetime_str:
                    return None
                try:
                    datetime_str = str(datetime_str).strip()

                    if " " in datetime_str:  # 格式: 114-04-07 13:00 或 1140407 1300
                        parts = datetime_str.split(" ")
                        if len(parts) == 2:
                            date_part = parts[0]
                            time_part = parts[1]

                            # 解析日期部分
                            if "-" in date_part and len(date_part) == 9:  # 114-04-07
                                date_parts = date_part.split("-")
                                year_part = int(date_parts[0]) + 1911
                                month_part = int(date_parts[1])
                                day_part = int(date_parts[2])
                            elif len(date_part) == 7:  # 舊格式 1140407
                                year_part = int(date_part[:3]) + 1911
                                month_part = int(date_part[3:5])
                                day_part = int(date_part[5:7])
                            else:
                                return None

                            # 解析時間部分
                            if ":" in time_part:  # 13:00
                                time_parts = time_part.split(":")
                                hour_part = int(time_parts[0])
                                minute_part = int(time_parts[1])
                            elif len(time_part) == 4:  # 1300
                                hour_part = int(time_part[:2])
                                minute_part = int(time_part[2:4])
                            else:
                                return None

                            return datetime(
                                year_part, month_part, day_part, hour_part, minute_part
                            )

                    return None
                except (ValueError, IndexError):
                    return None

            def str_to_int_strict(s: str) -> int:
                f = float(s)
                if not f.is_integer():
                    raise ValueError(f"不是整數值：{s!r}")
                return int(f)

            for field in required_fields:
                if not get_cell(field):
                    error_messages.append(f"缺少必填欄位: {field}")
            # 驗證受稽機關存在
            authority = await check_authority_exists(get_cell("機關名稱"))
            if not authority:
                error_messages.append(f"找不到機關: {get_cell('機關名稱')}")

            try:
                if get_cell("最後填寫日期"):
                    last_filled_date = parse_date_auto(get_cell("最後填寫日期"))
                else:
                    last_filled_date = None
            except ValueError:
                error_messages.append(
                    "最後填寫日期格式錯誤，應為 YYYY-MM-DD or 民國年日期格式"
                )

            try:
                fill_start_date = parse_date_auto(get_cell("填寫日期"))
                fill_end_date = (
                    last_filled_date if last_filled_date else fill_start_date
                )
            except ValueError:
                error_messages.append("填寫日期格式錯誤，應為 YYYY-MM-DD or 民國年格式")

            try:
                if get_cell("寄信時間"):
                    send_mail_at = parse_roc_datetime(get_cell("寄信時間"))
                else:
                    send_mail_at = None
            except ValueError:
                error_messages.append(
                    "寄信時間格式錯誤，應為民國年日期時間格式，例如: 114-04-07 13:00"
                )
            audit_date = parse_date_auto(get_cell("稽核日期"))
            if not audit_date:
                error_messages.append("稽核日期為必填欄位")

            # 如果有錯誤，加入錯誤清單
            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            authority_type = (
                authority.get("type_name", "") if authority.get("type_name") else ""
            )
            # 檢查刪除標記
            delete_flag = get_cell("刪除").upper().strip()
            is_deleted = delete_flag == "Y"
            social_engineering_year = datetime.strptime(audit_date, "%Y-%m-%d").year
            social_engineering_exercise_managment_id = get_cell("ID").strip()

            # 解析布林值欄位
            is_fully_completed = (
                True if get_cell("本年度填報標準") == "已達成" else False
            )

            # 準備資料
            management_data = {
                "social_engineering_year": social_engineering_year,  # 社交工程年度
                "authority_id": authority.get("id"),  # 機關id
                "authority_type": authority_type,  # 機關類別
                "authority_name": authority.get("authority_name"),  # 機關名稱
                "send_mail_at": send_mail_at,  # 寄信時間
                "last_filled_date": last_filled_date,  # 最後填寫日期
                "expected_fill_count": (
                    str_to_int_strict(get_cell("填寫次數"))
                    if get_cell("填寫次數")
                    else int(0)
                ),  # 應填次數
                "actual_fill_count": (
                    str_to_int_strict(get_cell("已填次數"))
                    if get_cell("已填次數")
                    else int(0)
                ),  # 已填次數
                "is_fully_completed": is_fully_completed,  # 本年度已達填報標準
                "fill_start_date": fill_start_date,  # 開始可填寫的日期
                "fill_end_date": fill_end_date,  # 結束可填寫的日期
                "is_deleted": is_deleted,
            }

            if social_engineering_exercise_managment_id:
                try:
                    ok = ValidateUUID(id=social_engineering_exercise_managment_id)
                except Exception:
                    continue
                async with get_gql_client() as client:
                    # 檢查是否已存在社交工程演練管理資料
                    result_mgmt = await client.execute(
                        "app/social_engineering_exercise/gql/get_social_engineering_exercise_management_by_id.gql",
                        {
                            "id": social_engineering_exercise_managment_id,
                        },
                    )
                social_engineering_exercise_management = result_mgmt.get(
                    "social_engineering_exercise_management"
                )
                if not social_engineering_exercise_management:
                    continue  # 如果沒有找到對應的社交工程演練管理資料，則跳過
                management_data["id"] = social_engineering_exercise_managment_id
                update_objects.append(management_data)
            else:
                management_objects.append(management_data)

        if not result["error_rows"]:
            async with get_gql_client() as client:
                if management_objects:
                    result_mgmt = await client.execute(
                        "app/social_engineering_exercise/gql/create_social_engineering_exercise_managements.gql",
                        {"objects": management_objects},
                    )
                    result["imported_count"] += len(
                        result_mgmt["insert_social_engineering_exercise_management"][
                            "returning"
                        ]
                    )
                if update_objects:
                    # 先查找機關ID
                    for mgmt in update_objects:
                        set_data = mgmt.copy()  # 複製，避免改到原資料
                        set_data.pop("id", None)  # 移除 id 欄位

                        result_mgmt = await client.execute(
                            "app/social_engineering_exercise/gql/update_social_engineering_exercise_management_by_id.gql",
                            {
                                "id": mgmt.get("id"),
                                "set": set_data,
                            },
                        )

                        if result_mgmt[
                            "update_social_engineering_exercise_management_by_pk"
                        ]:
                            result["imported_count"] += 1

        logger.info(
            f"匯入完成，操作者: {username}，成功匯入: {result['imported_count']} 筆，總行數: {result['total_rows']} 筆，錯誤行數: {len(result['error_rows'])} 筆"
        )
        return result
    except Exception as e:
        logger.error(f"使用者: {username}驗證並匯入社交工程演練管理資料發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"驗證並匯入社交工程演練管理資料發生錯誤: {str(e)}",
        )


async def get_social_engineering_exercise_managements_service(
    keyword: str | None = None,
    year: int | None = None,
    authority_name: str | None = None,
    authority_type: str | None = None,
    is_fully_completed: bool | None = None,
    page: int = 1,
    page_num: int = 1000000000,
) -> SocialEngineeringExerciseManagementResponse:
    """獲取社交工程演練管理資料"""
    query = {
        "is_deleted": {"_eq": False},
    }
    query_authority_name = []

    if keyword:
        query_authority_name.append({"authority_name": {"_ilike": f"%{keyword}%"}})
    if year:
        query.update({"year": {"_eq": year}})
    if authority_name:
        query_authority_name.append({"authority_name": {"_eq": authority_name}})
    if authority_type:
        query.update({"authority_type": {"_eq": authority_type}})
    if is_fully_completed:
        query.update({"is_fully_completed": {"_eq": is_fully_completed}})
    if query_authority_name:
        query.update({"_or": query_authority_name})

    async with get_gql_client() as client:
        # 檢查是否已存在社交工程演練管理資料
        result_mgmt = await client.execute(
            "app/social_engineering_exercise/gql/get_social_engineering_exercise_managements.gql",
            {
                "where": query,
                "limit": page_num,
                "offset": (page - 1) * page_num,
                "order_by": [{"created_at": "desc"}],
            },
        )
    count = result_mgmt["social_engineering_exercise_management_aggregate"]
    social_engineering_exercise_managements = result_mgmt.get(
        "social_engineering_exercise_management"
    )

    results = []
    for item in social_engineering_exercise_managements:
        results.append(
            SocialEngineeringExerciseManagement(
                id=item.get("id"),
                social_engineering_year=item.get("social_engineering_year"),
                authority_id=item.get("authority_id"),
                authority_type=item.get("authority_type"),
                authority_name=item.get("authority_name"),
                send_mail_at=item.get("send_mail_at"),
                last_filled_date=item.get("last_filled_date"),
                expected_fill_count=item.get("expected_fill_count"),
                actual_fill_count=item.get("actual_fill_count"),
                is_fully_completed=item.get("is_fully_completed"),
                fill_start_date=item.get("fill_start_date"),
                fill_end_date=item.get("fill_end_date"),
                is_deleted=item.get("is_deleted"),
            )
        )
    # 回傳結構要符合
    return {
        "page": page,
        "page_total": math.ceil(count["aggregate"]["count"] / page_num),
        "social_engineering_exercise_managements": results,
    }


async def get_social_engineering_exercise_managements_list_service(
    limit: int,
    offset: int,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    keyword: str | None = None,
    roc_year: int | None = None,
    authority_name: str | None = None,
    authority_type: str | None = None,
    is_fully_completed: bool | None = None,
    higher_name: str | None = None,
    central_name: str | None = None,
    property_name: str | None = None,
    security_level: str | None = None,
    authority_id: UUID | None = None,
) -> SocialEngineeringExerciseManagementResponse:
    """獲取社交工程演練管理資料"""
    search_query = {
        "is_deleted": {"_eq": False},
    }

    authority_query = {}
    if roc_year:
        year = roc_year + 1911  # 民國轉西元
        search_query.update({"social_engineering_year": {"_eq": year}})
    if authority_name:
        authority_query.update({"authority_name": {"_eq": authority_name}})
    if higher_name:
        authority_query.update({"highter_name": {"_eq": higher_name}})
    if central_name:
        authority_query.update({"central_name": {"_eq": central_name}})
    if authority_type:
        authority_query.update({"type_name": {"_eq": authority_type}})
    if property_name:
        authority_query.update({"property_name": {"_eq": property_name}})
    if security_level:
        authority_query.update({"security_level": {"_eq": security_level}})
    if authority_id:
        authority_query.update({"id": {"_eq": authority_id}})
    if authority_query:
        search_query.update({"authority": authority_query})

    if is_fully_completed is not None:
        search_query.update({"is_fully_completed": {"_eq": is_fully_completed}})

    order_by = []
    if sort_by == "roc_year":
        sort_by = "social_engineering_year"
    if sort_by not in [
        "authority_type",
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

    async with get_gql_client() as client:
        # 檢查是否已存在社交工程演練管理資料
        result_mgmt = await client.execute(
            "app/social_engineering_exercise/gql/get_social_engineering_exercise_managements.gql",
            {
                "where": search_query,
                "limit": limit,
                "offset": (offset - 1) * limit,
                "order_by": order_by,
            },
        )
    count = result_mgmt["social_engineering_exercise_management_aggregate"]
    social_engineering_exercise_managements = result_mgmt.get(
        "social_engineering_exercise_management"
    )

    results = []
    for item in social_engineering_exercise_managements:
        results.append(
            SocialEngineeringExerciseManagement(
                id=item.get("id"),
                social_engineering_year=item.get("social_engineering_year"),
                authority_id=item.get("authority_id"),
                authority_type=item.get("authority_type"),
                authority_name=item.get("authority_name"),
                send_mail_at=item.get("send_mail_at"),
                last_filled_date=item.get("last_filled_date"),
                expected_fill_count=item.get("expected_fill_count"),
                actual_fill_count=item.get("actual_fill_count"),
                is_fully_completed=item.get("is_fully_completed"),
                fill_start_date=item.get("fill_start_date"),
                fill_end_date=item.get("fill_end_date"),
                is_deleted=item.get("is_deleted"),
            )
        )
    # 回傳結構要符合
    return {
        "page": offset,
        "page_total": math.ceil(count["aggregate"]["count"] / limit),
        "social_engineering_exercise_managements": results,
    }
