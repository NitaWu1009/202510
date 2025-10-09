"""網路攻防演練管理匯入匯出服務模組

處理網路攻防演練管理的Excel匯入匯出功能
"""

import logging
from datetime import datetime
from io import BytesIO
from tempfile import SpooledTemporaryFile
from uuid import UUID

from fastapi import HTTPException, status
from openpyxl import load_workbook

from app.helper.generate.file import (
    convert_docx_to_pdf_odt,
    generate_excel_with_table,
    generate_word_with_table,
)
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client

logger = logging.getLogger(__name__)


async def validate_and_import_cyber_attack_defense_exercise_xlsx(
    file_bytes: bytes, username: str
) -> dict:
    """
    驗證並匯入網路攻防演練管理 XLSX 資料

    Args:
        file_bytes: XLSX 檔案內容
        username: 操作使用者名稱

    Returns:
        匯入結果字典
    """
    result = {"imported_count": 0, "total_rows": 0, "error_rows": []}

    logger.info(f"開始匯入網路攻防演練管理資料，操作者: {username}")

    try:

        # 必填欄位
        required_fields = [
            "稽核日期",
            "機關名稱",
            "填寫日期-起",
            "填寫日期-迄",
            "演練類型",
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
        current_year = datetime.now().year

        for row_number, row in enumerate(rows[1:], 2):
            result["total_rows"] += 1
            error_messages = []

            def get_cell(field):
                idx = header_index.get(field)
                if idx is None:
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
            if not get_cell("機關名稱"):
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
            fill_start_date = parse_roc_date(get_cell("填寫日期-起"))
            fill_end_date = parse_roc_date(get_cell("填寫日期-迄"))
            audit_date = parse_roc_date(get_cell("稽核日期"))

            if not fill_start_date:
                error_messages.append(
                    "填寫日期-起格式不正確，請使用民國年格式(如:114-01-01)"
                )
            if not fill_end_date:
                error_messages.append(
                    "填寫日期-迄格式不正確，請使用民國年格式(如:114-01-01)"
                )
            if not audit_date:
                error_messages.append(
                    "稽核日期格式不正確，請使用民國年格式(如:114-01-01)"
                )

            # 檢查日期邏輯
            if fill_start_date and fill_end_date and fill_start_date > fill_end_date:
                error_messages.append("填寫開始日期不能晚於結束日期")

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

            mail_sent_time = parse_roc_datetime(get_cell("寄信時間"))

            # 解析最後送審時間
            last_submit_time = parse_roc_datetime(get_cell("最後送審時間"))

            # 解析演練類型
            exercise_type_str = get_cell("演練類型").strip()
            exercise_type = None
            if exercise_type_str:
                if (
                    "實兵演練+社交工程演練" in exercise_type_str
                    or "0" in exercise_type_str
                ):
                    exercise_type = 0
                elif "實兵演練" in exercise_type_str or "1" in exercise_type_str:
                    exercise_type = 1
                else:
                    error_messages.append(
                        "演練類型格式不正確，請使用：實兵演練+社交工程演練 或 實兵演練"
                    )

            if error_messages:
                result["error_rows"].append(
                    {"row": row_number, "errors": error_messages}
                )
                continue

            # 解析填寫狀態
            fill_status_str = get_cell("填寫狀態")
            fill_status = fill_status_str in ["已完成", "完成", "Y", "y", "是"]

            # 檢查是否為更新現有記錄（有ID）還是新增記錄
            record_id = get_cell("ID").strip()

            # 準備資料
            management_data = {
                "authority_name": get_cell("機關名稱"),
                "fill_start_date": fill_start_date,
                "fill_end_date": fill_end_date,
                "fill_status": fill_status,
                "mail_sent_at": mail_sent_time,
                "last_submit_at": last_submit_time,
                "year": audit_date.year if audit_date else current_year,
                "exercise_type": exercise_type,
                "is_deleted": is_deleted,
            }

            if record_id:
                # 更新現有記錄
                try:
                    management_data["id"] = UUID(record_id)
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
                # 先查找機關ID並添加到management_objects中
                for mgmt in management_objects:
                    authority_name = mgmt["authority_name"]

                    # 查找機關ID
                    authority_result = await client.execute(
                        "app/cyber_attack_defense_exercise_management/gql/get_authority_by_name.gql",
                        {"authority_name": authority_name},
                    )

                    authorities = authority_result.get("authorities", [])
                    if authorities:
                        authority = authorities[0]
                        mgmt["authority_id"] = authority["id"]
                        mgmt["type_name"] = authority.get("type_name", "")
                    else:
                        # 如果找不到機關，記錄錯誤但繼續處理
                        logger.warning(f"找不到機關: {authority_name}")
                        mgmt["authority_id"] = None

                # 過濾掉沒有authority_id的資料
                valid_management_objects = [
                    mgmt for mgmt in management_objects if mgmt.get("authority_id")
                ]

                if valid_management_objects:
                    # 建立管理資料
                    result_mgmt = await client.execute(
                        "app/cyber_attack_defense_exercise_management/gql/create_cyber_attack_defense_exercise_management.gql",
                        {"objects": valid_management_objects},
                    )

                    total_imported += len(
                        result_mgmt["insert_cyber_attack_defense_exercise_management"][
                            "returning"
                        ]
                    )

            # 處理更新記錄
            if update_objects:
                # 先查找機關ID
                for mgmt in update_objects:
                    authority_name = mgmt["authority_name"]

                    # 查找機關ID
                    authority_result = await client.execute(
                        "app/cyber_attack_defense_exercise_management/gql/get_authority_by_name.gql",
                        {"authority_name": authority_name},
                    )

                    authorities = authority_result.get("authorities", [])
                    if authorities:
                        authority = authorities[0]
                        mgmt["authority_id"] = authority["id"]
                        mgmt["type_name"] = authority.get("type_name", "")
                    else:
                        logger.warning(f"找不到機關: {authority_name}")
                        mgmt["authority_id"] = None

                # 過濾掉沒有authority_id的資料
                valid_update_objects = [
                    mgmt for mgmt in update_objects if mgmt.get("authority_id")
                ]

                # 逐個更新記錄
                for mgmt in valid_update_objects:
                    try:
                        update_result = await client.execute(
                            "app/cyber_attack_defense_exercise_management/gql/update_cyber_attack_defense_exercise_management_full.gql",
                            {
                                "id": mgmt["id"],
                                "authority_id": mgmt["authority_id"],
                                "authority_name": mgmt["authority_name"],
                                "type_name": mgmt["type_name"],
                                "fill_start_date": mgmt["fill_start_date"],
                                "fill_end_date": mgmt["fill_end_date"],
                                "fill_status": mgmt["fill_status"],
                                "mail_sent_at": mgmt["mail_sent_at"],
                                "last_submit_at": mgmt["last_submit_at"],
                                "year": mgmt["year"],
                                "exercise_type": mgmt["exercise_type"],
                                "is_deleted": mgmt["is_deleted"],
                            },
                        )
                        if update_result.get(
                            "update_cyber_attack_defense_exercise_management_by_pk"
                        ):
                            total_imported += 1
                    except Exception as e:
                        logger.warning(f"更新記錄失敗 {mgmt['id']}: {e}")

            result["imported_count"] = total_imported

        logger.info(
            f"匯入完成，操作者: {username}，成功匯入: {result['imported_count']} 筆，總行數: {result['total_rows']} 筆，錯誤行數: {len(result['error_rows'])} 筆"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(
            "匯入網路攻防演練管理資料失敗，操作者: %s，錯誤: %s", username, str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯入失敗: {str(e)}",
        )

    return result


async def export_cyber_attack_defense_exercise_management(
    year: int = None,
    authority_name: str = None,
    type_name: str = None,
    mail_sent: bool = None,
    fill_status: bool = None,
    exercise_type: int = None,
    keyword: str = None,
    file_type: FileType = FileType.xlsx,
) -> BytesIO:
    """
    匯出網路攻防演練管理資料為指定格式檔案

    Args:
        year: 要匯出的年度，None表示匯出所有年度
        authority_name: 機關名稱篩選
        type_name: 機關別篩選
        mail_sent: 是否已寄信篩選
        fill_status: 填寫狀態篩選
        exercise_type: 演練類型篩選（0-實兵演練+社交工程演練 1-實兵演練）
        keyword: 關鍵字模糊搜尋（搜尋機關名稱、機關別等欄位）
        file_type: 匯出檔案格式

    Returns:
        指定格式檔案的BytesIO物件
    """
    try:
        async with get_gql_client() as client:
            # 準備查詢條件
            where_conditions = {}

            if year:
                where_conditions["year"] = {"_eq": year}
            if authority_name:
                where_conditions["authority_name"] = {"_ilike": f"%{authority_name}%"}
            if type_name:
                where_conditions["type_name"] = {"_ilike": f"%{type_name}%"}
            if mail_sent is not None:
                where_conditions["mail_sent_at"] = {"_is_null": not mail_sent}
            if fill_status is not None:
                where_conditions["fill_status"] = {"_eq": fill_status}
            if exercise_type is not None:
                where_conditions["exercise_type"] = {"_eq": exercise_type}
            if keyword:
                # 關鍵字模糊搜尋多個欄位
                where_conditions["_or"] = [
                    {"authority_name": {"_ilike": f"%{keyword}%"}},
                    {"type_name": {"_ilike": f"%{keyword}%"}},
                ]

            # 預設只顯示未刪除的資料
            where_conditions["is_deleted"] = {"_eq": False}

            # 取得網路攻防演練管理資料
            result = await client.execute(
                "app/cyber_attack_defense_exercise_management/gql/get_cyber_attack_defense_exercise_management_with_filters.gql",
                {"where": where_conditions},
            )

            exercises = result.get("cyber_attack_defense_exercise_management", [])

            # 準備Excel資料 - 對應實際的Excel格式
            headers = [
                "ID",
                "稽核日期",
                "機關名稱",
                "填寫日期-起",
                "填寫日期-迄",
                "演練類型",
                "寄信時間",
                "填寫狀態",
                "審核狀態",
                "最後送審時間",
                "逾期",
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

            def format_roc_datetime(datetime_obj):
                """將日期時間轉換為民國年格式 114-04-07 13:00"""
                if not datetime_obj:
                    return ""
                if isinstance(datetime_obj, str):
                    try:
                        datetime_obj = datetime.fromisoformat(
                            datetime_obj.replace("Z", "+00:00")
                        )
                    except:
                        return datetime_obj
                year = datetime_obj.year - 1911
                return f"{year:03d}-{datetime_obj.month:02d}-{datetime_obj.day:02d} {datetime_obj.hour:02d}:{datetime_obj.minute:02d}"

            def format_exercise_type(exercise_type):
                """格式化演練類型"""
                if exercise_type == 0:
                    return "實兵演練+社交工程演練"
                elif exercise_type == 1:
                    return "實兵演練"
                else:
                    return ""

            data_rows = []
            for exercise in exercises:
                # 計算稽核日期（可以用填寫開始日期）
                audit_date = format_roc_date(exercise.get("fill_start_date"))

                row = [
                    str(exercise.get("id", "")),
                    audit_date,
                    exercise.get("authority_name", ""),
                    format_roc_date(exercise.get("fill_start_date")),
                    format_roc_date(exercise.get("fill_end_date")),
                    format_exercise_type(exercise.get("exercise_type")),
                    format_roc_datetime(exercise.get("mail_sent_at")),
                    "已完成" if exercise.get("fill_status") else "填寫中",
                    "已審核",  # 預設值，因為DB還沒有這個欄位
                    format_roc_datetime(exercise.get("last_submit_at")),
                    "",  # 逾期欄位暫時為空，需要computed field
                    "Y" if exercise.get("is_deleted") else "",  # 刪除標記
                ]
                data_rows.append(row)

            # 根據檔案格式生成不同類型的檔案
            title = "網路攻防演練管理"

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

    except Exception as e:
        logger.exception("匯出網路攻防演練管理資料失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯出失敗: {str(e)}",
        )
