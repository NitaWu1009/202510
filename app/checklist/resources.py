import logging
from uuid import uuid4

import pandas as pd
from fastapi import HTTPException, status

from app.audit_document.resources import get_type_id_by_year_type
from app.helper.graphql.client import get_gql_client
from app.observer.observer_graphql import check_dimension_exists
from app.phrases.resources import check_checklist_category_exists

logger = logging.getLogger(__name__)


async def validate_and_import_checklist_xlsx(file_bytes: bytes) -> dict:
    """
    驗證並匯入稽核場次 XLSX 資料

    Args:
        file_bytes: XLSX bytes file
        username: 執行匯入的用戶名稱

    Returns:
        匯入結果
    """

    result = {"error_rows": []}
    df_raw = pd.read_excel(file_bytes, sheet_name="工作表1", header=None)

    # 表格資訊
    meta_info = df_raw.iloc[0:3, 0:3]
    meta_dict = {row[0]: row[1] for row in meta_info.values if pd.notna(row[0])}

    # 年份
    year = meta_dict.get("年度", "")
    if not year:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "無法取得年份")
    else:
        year = int(year) + 1911
    type_id = await get_type_id_by_year_type(year, "checklist_management")
    if not type_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"無法取得年份 {year} 的查檢表id"
        )

    # 類型
    category_name = meta_dict.get("類型", "")
    checklist_category = await check_checklist_category_exists(category_name)
    if not checklist_category:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "類型不存在")

    async with get_gql_client() as client:
        results = await client.execute(
            "app/checklist/gql/check_checklist_exist.gql",
            {
                "type_id": type_id,
                "category_id": checklist_category["id"],
            },
        )
    if results["checklist"]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"已存在'{category_name}'類型之查檢表"
        )
    # 建立查檢表
    checklist_id = uuid4()
    checklist = {
        "id": checklist_id,
        "category_id": checklist_category["id"],
        "type_id": type_id,
        "name": meta_dict.get("文件名稱", ""),
    }
    # 表格資料
    df_table = pd.read_excel(file_bytes, sheet_name="工作表1", header=4)
    checklist_import_items = df_table.to_dict(orient="records")
    keys = [
        "大項標題",
        "構面",
        "大項順序",
        "內文",
        "稽核重點",
        "稽核依據",
        "稽核參考基準",
        "稽核佐證資料",
        "稽核代碼",
        "順序",
    ]
    dimension = []
    topic_keys = {}
    checklist_topic_items, checklist_items = [], []
    for row_number, checklist_import_item in enumerate(checklist_import_items[1:]):
        error_messages = []
        for key in keys:
            if not checklist_import_item.get(key):
                error_messages.append(f"{key}欄位為空值")
        dimension_name = checklist_import_item.get("構面")
        dimension = await check_dimension_exists(dimension_name)
        if not dimension:
            error_messages.append(f"找不到構面: {dimension_name}")
        topic_key = f"{dimension['id']}_{checklist_import_item.get('大項順序')}"
        checklist_topic_id = topic_keys.get(topic_key)
        if not checklist_topic_id:
            checklist_topic_id = uuid4()
            topic_keys.update({topic_key: checklist_topic_id})
            checklist_topic_items.append(
                {
                    "id": checklist_topic_id,
                    "checklist_id": checklist_id,
                    "title": checklist_import_item.get("大項標題"),
                    "order": checklist_import_item.get("大項順序"),
                    "dimension_id": dimension["id"],
                }
            )
        checklist_items.append(
            {
                "topic_id": checklist_topic_id,
                "content": checklist_import_item.get("內文"),
                "audit_focus": checklist_import_item.get("稽核重點"),
                "audit_basis": checklist_import_item.get("稽核依據"),
                "audit_reference": checklist_import_item.get("稽核參考基準"),
                "audit_evidence": checklist_import_item.get("稽核佐證資料"),
                "audit_code": checklist_import_item.get("稽核代碼"),
                "order": checklist_import_item.get("順序"),
            }
        )
        if error_messages:
            result["error_rows"].append({"row": row_number, "errors": error_messages})
    async with get_gql_client() as client:
        await client.execute(
            "app/checklist/gql/insert_checklist.gql",
            {
                "checklist": checklist,
                "checklist_topics": checklist_topic_items,
                "checklist_items": checklist_items,
            },
        )
    return result
