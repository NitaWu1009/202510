import logging

from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType

logger = logging.getLogger(__name__)


def export_central_authority_audit_process_management_task_file(
    data: list, file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from 稽核管考 > 主管機關審核列表 using the shared generation function.

    Args:
        data: List of 稽核管考 > 主管機關審核列表 data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
        "年度",
        "管考日期",
        "填寫日期",
        "場次時間",
        "受稽機關名稱",
        "受稽上級機關",
        "受稽中央目的事業主管機關",
        "未填寫",
        "完成",
        "持續追蹤",
        "審核狀態",
    ]

    # 處理資料並轉換為適合 generate_file_with_table 的格式
    table_data = []
    for task in data:
        task = task.model_dump()
        # 處理機關相關資訊
        year = task.get("year")
        audit_date = task.get("audit_date")
        fill_date = f"{task.get('fill_date_from')}~{task.get('fill_date_to')}"
        on_site_audit_date = task.get("on_site_audit_date")
        authority_name = task.get("authority_name")
        highter_name = task.get("highter_name")
        central_name = task.get("central_name")
        num_of_not_filled = task.get("num_of_not_filled")
        num_of_filled = task.get("num_of_filled")
        num_of_keep_trace = task.get("num_of_keep_trace")
        audited_process_status = task.get(
            "audited_process_status"
        )  # 稽核管考狀態: 0:填寫中 1:上級機關審核中 2:主管機關審核中 3:審核完成 4:上級幾管審核退回 5:主管機關審核退回
        audit_status_map = {
            0: "填寫中",
            1: "上級機關審核中",
            2: "主管機關審核中",
            3: "審核完成",
            4: "上級幾管審核退回",
            5: "主管機關審核退回",
        }

        row = [
            year,  # "年度"
            audit_date,  # "管考日期"
            fill_date,  # "填寫日期"
            on_site_audit_date,  # "場次時間"
            authority_name,  # "受稽機關名稱"
            highter_name,  # "受稽上級機關"
            central_name,  # "受稽中央目的事業主管機關"
            num_of_not_filled,  # "未填寫"
            num_of_filled,  # "完成"
            num_of_keep_trace,  # "持續追蹤"
            audit_status_map.get(audited_process_status),  # "審核狀態"
        ]

        table_data.append(row)

    # 產生檔案
    return generate_file_with_table(
        title="稽核管考主管機關審核列表",
        table_titles=table_titles,
        table_data=table_data,
        file_type=file_type,
        username=username,
    )


def export_checklist_pre_audit_notification_file(
    checklists: list[dict],
    checklist_entries: list[dict],
    file_type: FileType = FileType.xlsx,
    username: str = "",
    page_type: str = "",
):
    """
    Create file from 稽核作業執行 > 稽核團隊行前通知 > 填寫。 using the shared generation function.

    Args:
        checklists(list[dict]): 該場次及填寫者構面的所填寫的查檢表格式。
        checklist_entries(list[dict]): 該用戶對場次所填寫的查檢表書審項目。
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """

    # 設定表頭
    table_titles = [
        "稽核項目",
        "書審項目",
        "符合",
        "部分符合",
        "不符合",
        "不適用",
        "簡述符合、部分符合、不符合或不適用之原因",
        "紀錄文件",
        "書審項目",
    ]
    CHECKLIST_RESULT_MAP = {
        0: "符合",
        1: "部分符合",
        2: "不適用",
        3: "不符合",
    }
    PAGE_TYPE_MAP = {
        "committee": "書面審核委員填寫",
        "observer": "書面觀察員員填寫",
        "observation": "書面觀摩人員填寫",
    }
    # 處理資料並轉換為適合 generate_file_with_table 的格式
    result_rows = []
    checklist = checklists[0]
    checklist.get("name")
    for topic in checklist["checklist_topics"]:
        topic_prefix = str(topic["order"])
        for idx, item in enumerate(topic["checklist_items"], start=1):
            item_code = f"{topic_prefix}.{idx}"
            for entry in item["checklist_entries"]:
                result_text = CHECKLIST_RESULT_MAP.get(
                    entry["checklist_result"], "未知"
                )
                row = [
                    item_code,
                    item["content"],
                    "V" if result_text == "符合" else "",
                    "V" if result_text == "部分符合" else "",
                    "V" if result_text == "不適用" else "",
                    "V" if result_text == "不符合" else "",
                    entry.get("checklist_reason") or "",
                    entry.get("checklist_record") or "",
                ]
                result_rows.append(row)

    # 產生檔案
    return generate_file_with_table(
        title="稽核團隊行前通知-" + PAGE_TYPE_MAP.get(page_type, "書面審核委員填寫"),
        table_titles=table_titles,
        table_data=result_rows,
        file_type=file_type,
        username=username,
    )


def export_social_engineering_exercise_management_file(
    data: list, file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from 社交工程演練管理列表 using the shared generation function.

    Args:
        data: List of 社交工程演練管理列表 data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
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

    # 處理資料並轉換為適合 generate_file_with_table 的格式
    table_data = []
    for task in data:
        task = task.model_dump()
        # 處理社交工程管理相關資訊
        id = str(task.get("id"))  # ID
        audit_date = task.get("fill_start_date")  # 稽核日期
        authority_name = task.get("authority_name")  # 機關名稱
        fill_start_date = task.get("fill_start_date")  # 填寫日期
        expected_fill_count = task.get("expected_fill_count")  # 填寫次數
        send_mail_at = task.get("send_mail_at")  # 寄信時間
        last_filled_date = task.get("last_filled_date")  # 最後填寫日期
        actual_fill_count = task.get("actual_fill_count")  # 已填次數
        is_fully_completed = (
            "已達成" if task.get("is_fully_completed") else "未達成"
        )  # 本年度填報標準
        is_deleted = "Y" if task.get("is_deleted") else "N"  # 刪除
        row = [
            id,  # ID
            audit_date,  # 稽核日期
            authority_name,  # 機關名稱
            fill_start_date,  # 填寫日期
            expected_fill_count,  # 填寫次數
            send_mail_at,  # 寄信時間
            last_filled_date,  # 最後填寫日期
            actual_fill_count,  # 已填次數
            is_fully_completed,  # 本年度填報標準
            is_deleted,  # 刪除
        ]

        table_data.append(row)

    # 產生檔案
    return generate_file_with_table(
        title="社交工程演練管理",
        table_titles=table_titles,
        table_data=table_data,
        file_type=file_type,
        username=username,
    )
