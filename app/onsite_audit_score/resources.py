import logging
from uuid import uuid4

import pandas as pd
from fastapi import HTTPException, status

from app.audit_document.resources import get_type_id_by_year_type
from app.helper.graphql.client import get_gql_client
from app.observer.observer_graphql import check_dimension_exists
from app.phrases.resources import check_audit_score_category_exists

logger = logging.getLogger(__name__)


async def validate_and_import_onsite_audit_score_xlsx(file_bytes: bytes) -> dict:
    """
    驗證並匯入稽核場次 XLSX 資料

    Args:
        file_bytes: XLSX bytes file
        username: 執行匯入的用戶名稱

    Returns:
        匯入結果
    """

    result = {"error_rows": []}
    # 讀取整份 Excel
    df = pd.read_excel(file_bytes, sheet_name="工作表1", header=None)

    # ---- 1. 取 metadata ----
    meta_dict = {
        "年度": df.iloc[0, 1],
        "文件名稱": df.iloc[1, 1],
        "類型": df.iloc[2, 1],
        "備註": df.iloc[3, 1],
    }

    # ---- 2. 從第5列開始取表格 ----
    table_df = pd.read_excel(
        file_bytes,
        sheet_name="工作表1",
        skiprows=5,
        names=["構面", "稽核項目", "最高分"],
    )

    # 轉成 dict
    table_records = table_df.to_dict(orient="records")

    # 年份
    year = meta_dict.get("年度", "")
    if not year:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "無法取得年份")
    else:
        year = int(year) + 1911
    type_id = await get_type_id_by_year_type(year, "onsite_audit_score_sheet")
    if not type_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"無法取得年份 {year} 的實地稽核評分表id"
        )

    # 類型
    audit_score_category_name = meta_dict.get("類型", "")
    audit_score_category = await check_audit_score_category_exists(
        audit_score_category_name
    )
    if not audit_score_category:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "類型不存在")

    async with get_gql_client() as client:
        results = await client.execute(
            "app/onsite_audit_score/gql/check_onsite_audit_score_exists.gql",
            {
                "type_id": type_id,
                "category_id": audit_score_category["id"],
            },
        )
    if results["onsite_audit_score_sheet"]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"已存在'{audit_score_category_name}'類型之實地稽核評分表",
        )
    # 建立查檢表
    onsite_audit_score_id = uuid4()
    onsite_audit_score = {
        "id": onsite_audit_score_id,
        "category_id": audit_score_category["id"],
        "type_id": type_id,
        "name": meta_dict.get("文件名稱", ""),
        "note": meta_dict.get("備註", ""),
    }
    # 表格資料
    dimension = []
    score_items = []
    for row_number, checklist_import_item in enumerate(table_records):
        error_messages = []
        dimension_name = checklist_import_item.get("構面")
        dimension = await check_dimension_exists(dimension_name)
        if not dimension:
            error_messages.append(f"找不到構面: {dimension_name}")

        score_items.append(
            {
                "sheet_id": onsite_audit_score_id,
                "content": checklist_import_item.get("稽核項目"),
                "max_score": checklist_import_item.get("最高分"),
                "dimension_id": dimension["id"],
            }
        )
        if error_messages:
            result["error_rows"].append({"row": row_number, "errors": error_messages})
    async with get_gql_client() as client:
        await client.execute(
            "app/onsite_audit_score/gql/insert_onsite_audit_score.gql",
            {
                "score_sheet": onsite_audit_score,
                "score_items": score_items,
            },
        )
    return result
