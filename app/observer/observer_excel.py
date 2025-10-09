"""
Export utilities for observer data.
"""

from typing import Any

from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType


def create_observer_file(
    data: list[dict[str, Any]], file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from observer data using the shared generation function.

    Args:
        data: List of observer data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    # 設定表頭
    table_titles = [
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

    # 處理資料並轉換為適合 generate_excel_with_table 的格式
    table_data = []
    for next_observer in data:
        # 提取構面（如果有）
        dimension_name = None
        if next_observer.get("dimension") and next_observer["dimension"].get("name"):
            dimension_name = next_observer["dimension"]["name"]

        # 提取身份（如果有）
        observer_train_status = None
        if next_observer.get("observer_train_status") and next_observer[
            "observer_train_status"
        ].get("value"):
            observer_train_status = next_observer["observer_train_status"]["value"]

        # 提取背心尺寸（如果有）
        clothes_size = None
        if next_observer.get("clothes_size") and next_observer["clothes_size"].get(
            "size"
        ):
            clothes_size = next_observer["clothes_size"]["size"]

        # 提取飲食習慣（如果有）
        diet_type = None
        if next_observer.get("diet_type") and next_observer["diet_type"].get("name"):
            diet_type = next_observer["diet_type"]["name"]

        # 提取機關資訊（如果有）
        authority_name = None
        higher_name = None
        central_name = None
        if next_observer.get("authority"):
            authority_name = next_observer["authority"].get("authority_name")
            higher_name = next_observer["authority"].get("highter_name")
            central_name = next_observer["authority"].get("central_name")

        # 建立資料列
        row = [
            authority_name,
            higher_name,
            central_name,
            next_observer.get("name"),
            next_observer.get("phone_number"),
            next_observer.get("email"),
            dimension_name,
            observer_train_status,
            next_observer.get("job_title"),
            "是" if next_observer.get("is_educated") else "否",
            clothes_size,
            next_observer.get("division"),
            next_observer.get("special_feedback"),
            next_observer.get("plate"),
            diet_type,
            next_observer.get("begin_year"),
            next_observer.get("comments"),
        ]
        table_data.append(row)

    # 使用共用的檔案生成函數，支援多種格式
    return generate_file_with_table(
        file_type, "觀察員資料庫", table_titles, table_data, username
    )


def create_next_observer_file(
    data: list[dict[str, Any]], file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from next_observer data using the shared generation function.

    Args:
        data: List of next observer data dictionaries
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

    # 處理資料並轉換為適合 generate_excel_with_table 的格式
    table_data = []
    for next_observer in data:
        # 提取構面（如果有）
        dimension_name = None
        if next_observer.get("dimension") and next_observer["dimension"].get("name"):
            dimension_name = next_observer["dimension"]["name"]

        # 提取身份（如果有）
        observer_train_status = None
        if next_observer.get("observer_train_status") and next_observer[
            "observer_train_status"
        ].get("value"):
            observer_train_status = next_observer["observer_train_status"]["value"]

        # 提取背心尺寸（如果有）
        clothes_size = None
        if next_observer.get("clothes_size") and next_observer["clothes_size"].get(
            "size"
        ):
            clothes_size = next_observer["clothes_size"]["size"]

        # 提取飲食習慣（如果有）
        diet_type = None
        if next_observer.get("diet_type") and next_observer["diet_type"].get("name"):
            diet_type = next_observer["diet_type"]["name"]

        # 提取機關資訊（如果有）
        authority_name = None
        higher_name = None
        central_name = None
        if next_observer.get("authority"):
            authority_name = next_observer["authority"].get("authority_name")
            higher_name = next_observer["authority"].get("highter_name")
            central_name = next_observer["authority"].get("central_name")

        # 建立資料列
        row = [
            next_observer.get("year"),
            authority_name,
            higher_name,
            central_name,
            next_observer.get("name"),
            next_observer.get("phone_number"),
            next_observer.get("email"),
            dimension_name,
            observer_train_status,
            next_observer.get("job_title"),
            "是" if next_observer.get("is_educated") else "否",
            clothes_size,
            next_observer.get("division"),
            next_observer.get("special_feedback"),
            next_observer.get("plate"),
            diet_type,
            next_observer.get("begin_year"),
            next_observer.get("comments"),
        ]
        table_data.append(row)

    # 使用共用的檔案生成函數，支援多種格式
    return generate_file_with_table(
        file_type, "年度觀察員", table_titles, table_data, username
    )


def create_selection_next_observer_file(
    data: list[dict[str, Any]], file_type: FileType = FileType.xlsx, username: str = ""
):
    """
    Create file from next_observer data using the shared generation function.

    Args:
        data: List of next observer data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
        "年度",
        "類型",
        "AI推薦",
        "推薦機關/觀察員",
        "機關名稱及單位",
        "姓名",
        "職稱",
        "資安專職人員",
        "主辦/協辦資安業務",
        "主辦/協辦資安業務年資",
        "資安稽核經驗年資",
        "公務電話/公務電子郵件",
        "持有證照（含版本）",
        "擬參與之稽核構面",
        "是否入選",
    ]

    # 處理資料並轉換為適合 generate_excel_with_table 的格式
    table_data = []
    for next_observer in data:
        # 提取構面（如果有）
        dimension_name = None
        if next_observer.get("dimension") and next_observer["dimension"].get("name"):
            dimension_name = next_observer["dimension"]["name"]
        # 提取機關資訊（如果有）
        authority_name = None
        if next_observer.get("authority"):
            authority_name = next_observer["authority"].get("authority_name")
        (
            recommended_types,
            recommended_names,
            job_titles,
            is_security_person,
            security_categories,
            years_of_security_experiences,
            years_of_security_audits,
            phone_number_emails,
            certificates,
        ) = ([], [], [], [], [], [], [], [], [])
        for recommender_next_observer in next_observer["recommender_next_observers"]:
            if recommender_next_observer.get("observer_inquiry", {}).get(
                "pre_observer_id"
            ):
                recommended_type = "觀察員推薦"
                recommended_name = recommender_next_observer["observer_inquiry"][
                    "pre_observer"
                ]["name"]
            elif recommender_next_observer.get("observer_inquiry", {}).get(
                "authority_id"
            ):
                recommended_type = "機關推薦"
                recommended_name = recommender_next_observer["observer_inquiry"][
                    "authority"
                ]["authority_name"]
            recommended_types.append(recommended_type)
            recommended_names.append(recommended_name)
            job_titles.append(recommender_next_observer.get("job_title", ""))
            is_security_person.append(
                "是" if recommender_next_observer["is_security_person"] else "否"
            )
            security_categories.append(
                recommender_next_observer.get("security_category", "")
            )
            years_of_security_experiences.append(
                str(recommender_next_observer.get("years_of_security_experience", ""))
            )
            years_of_security_audits.append(
                str(recommender_next_observer.get("years_of_security_audit", ""))
            )
            phone_number_emails.append(
                f"{recommender_next_observer.get('phone_number', '')} / {recommender_next_observer.get('email', '')}"
            )
            certificates.append(recommender_next_observer.get("certificates", ""))

        # 建立資料列
        row = [
            (
                next_observer["year"] - 1911
                if next_observer["year"] >= 1911
                else next_observer["year"]
            ),
            "\n".join(recommended_types) if recommended_types else "新增",
            "是" if next_observer["is_ai_recommend"] else "否",
            "\n".join(recommended_names),
            authority_name,
            next_observer.get("name"),
            "\n".join(job_titles),
            "\n".join(is_security_person),
            "\n".join(security_categories),
            "\n".join(years_of_security_experiences),
            "\n".join(years_of_security_audits),
            "\n".join(phone_number_emails),
            "\n".join(certificates),
            dimension_name,
            "是" if next_observer.get("is_selected") else "否",
        ]
        table_data.append(row)
    # 使用共用的檔案生成函數，支援多種格式
    return generate_file_with_table(
        file_type, "遴選觀察員", table_titles, table_data, username
    )
