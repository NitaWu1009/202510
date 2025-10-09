"""
Export utilities for committee data.
"""

from typing import Any

from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType


def create_committee_file(
    data: list[dict[str, Any]], file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from committee data using the shared generation function.

    Args:
        data: List of committee data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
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

    # 處理資料並轉換為適合 generate_file_with_table 的格式
    table_data = []
    for committee in data:
        # 處理機關相關資訊
        authority_name = ""
        highter_name = ""
        central_name = ""
        if committee.get("authority"):
            authority_name = committee["authority"].get("authority_name", "")
            highter_name = committee["authority"].get("highter_name", "")
            central_name = committee["authority"].get("central_name", "")

        # 處理構面資訊
        dimension_name = ""
        if committee.get("dimension"):
            dimension_name = committee["dimension"].get("name", "")

        # 處理委員類型
        committee_type_name = ""
        if committee.get("committee_type"):
            committee_type_name = committee["committee_type"].get("name", "")

        # 處理飲食偏好
        diet_type = ""
        if committee.get("diet_type"):
            diet_type = committee["diet_type"].get("name", "")

        # 處理衣服尺寸
        clothes_size = ""
        if committee.get("clothes_size"):
            clothes_size = committee["clothes_size"].get("size", "")

        # 處理郵寄地址
        mailing_address = ""
        if (
            committee.get("addr_city")
            and committee.get("addr_dict")
            and committee.get("addr_road")
        ):
            mailing_address = f"{committee['addr_city']}{committee['addr_dict']}{committee['addr_road']}"

        # 處理戶籍地址
        origin_address = ""
        if (
            committee.get("origin_addr_city")
            and committee.get("origin_addr_dict")
            and committee.get("origin_addr_road")
        ):
            origin_address = f"{committee['origin_addr_city']}{committee['origin_addr_dict']}{committee['origin_addr_road']}"

        # 處理是否為領隊
        is_leader_text = "是" if committee.get("is_leader", False) else "否"

        row = [
            authority_name,
            highter_name,
            central_name,
            committee.get("name", ""),
            committee.get("phone_number", ""),
            committee.get("mobile_number", ""),
            committee.get("email", ""),
            dimension_name,
            committee_type_name,
            committee.get("job_title", ""),
            committee.get("skill", ""),
            committee.get("special_feedback", ""),
            committee.get("comments", ""),
            committee.get("plate", ""),
            diet_type,
            clothes_size,
            mailing_address,
            origin_address,
            committee.get("bank_account", ""),
            is_leader_text,
        ]

        table_data.append(row)

    # 產生檔案
    return generate_file_with_table(
        title="稽核委員資料庫",
        table_titles=table_titles,
        table_data=table_data,
        file_type=file_type,
        username=username,
    )


def create_next_committee_file(
    data: list[dict[str, Any]], file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from next committee data using the shared generation function.

    Args:
        data: List of next committee data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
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

    # 處理資料並轉換為適合 generate_file_with_table 的格式
    table_data = []
    for committee in data:
        # 處理機關相關資訊
        authority_name = ""
        highter_name = ""
        central_name = ""
        if committee.get("authority"):
            authority_name = committee["authority"].get("authority_name", "")
            highter_name = committee["authority"].get("highter_name", "")
            central_name = committee["authority"].get("central_name", "")

        # 處理構面資訊
        dimension_name = ""
        if committee.get("dimension"):
            dimension_name = committee["dimension"].get("name", "")

        # 處理委員類型
        committee_type_name = ""
        if committee.get("committee_type"):
            committee_type_name = committee["committee_type"].get("name", "")

        # 處理飲食偏好
        diet_type = ""
        if committee.get("diet_type"):
            diet_type = committee["diet_type"].get("name", "")

        # 處理布林值欄位轉換為中文顯示
        is_agree_text = "是" if committee.get("is_agree", False) else "否"
        is_ai_recommend_text = "是" if committee.get("is_ai_recommend", False) else "否"
        is_selected_text = "是" if committee.get("is_selected", False) else "否"

        row = [
            committee.get("year", ""),
            authority_name,
            highter_name,
            central_name,
            committee.get("name", ""),
            committee.get("mobile_number", ""),
            committee.get("email", ""),
            dimension_name,
            committee_type_name,
            committee.get("job_title", ""),
            committee.get("special_feedback", ""),
            committee.get("comment", ""),
            committee.get("plate", ""),
            diet_type,
            committee.get("bank_account", ""),
            is_agree_text,
            is_ai_recommend_text,
            is_selected_text,
        ]

        table_data.append(row)

    # 產生檔案
    return generate_file_with_table(
        title="年度稽核委員資料庫",
        table_titles=table_titles,
        table_data=table_data,
        file_type=file_type,
        username=username,
    )
