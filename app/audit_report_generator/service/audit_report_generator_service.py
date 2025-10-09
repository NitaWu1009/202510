import logging
from collections import defaultdict
from uuid import UUID

from fastapi import HTTPException

from app.helper.graphql.client import get_flexible_gql_client, get_gql_client
from app.utils.audit_session_service import get_audit_session_year
from app.utils.auto_generate_gql_service import generate_get_query

from ..schema import (
    AuditReporterGeneratorItemStatus,
    PostAuditReportGeneratorItemsInput,
)

logger = logging.getLogger(__name__)


async def create_audit_report_generator_service(
    audit_session_id: UUID,
):
    """
    處理新增稽核報告產制所需的服務。

    Args:
        audit_session_id (UUID): 稽核場次id.

    """

    audit_report_generator_entry_objects = (
        await get_prepare_audit_report_generator_service(audit_session_id)
    )
    await upsert_audit_report_generator_service(audit_report_generator_entry_objects)
    return True


async def get_prepare_audit_report_generator_service(
    audit_session_id: UUID,
) -> PostAuditReportGeneratorItemsInput:
    """
    準備稽核報告產製服務的資料格式。

    Args:
        audit_session_id (UUID): 稽核場次ID。

    Returns:
        audit_report_generator_objects (list): 回傳所有撈到的稽核發現列表包含查檢表跟技檢。
    """
    audit_report_generator_objects = []

    technical_inspection_entries_resp = await get_technical_inspection_entries_service(
        audit_session_id
    )

    for entry in technical_inspection_entries_resp:
        # 技檢
        audit_report_generator_object = {
            "audit_session_id": entry.get("audit_session_id"),
            "phrase_name": None,
            "dimension_id": None,
            "name": None,
            "next_committees_id": None,
            "content_category": False,
            "content": entry.get("content"),
            "note": None,
            "audit_form_type": "technical_inspection",
            "audit_form_category": entry.get("audit_form_category"),
        }
        audit_report_generator_objects.append(audit_report_generator_object)
    return audit_report_generator_objects


async def get_technical_inspection_entries_service(
    audit_session_id: UUID,
) -> list:
    """獲取技檢稽核發現"""
    technical_inspection_entry_objects = []
    async with get_gql_client() as c:
        technical_inspection_entries_resp = await c.execute(
            "app/audit_report_generator/gql/get_technical_inspection_entries_by_audit_session_id.gql",
            {"audit_session_id": audit_session_id},
        )

    technical_inspection_entry = technical_inspection_entries_resp.get(
        "technical_inspection_entry"
    )
    result = defaultdict(list)

    for item in technical_inspection_entry:
        key = str(item["technical_inspection_item_id"])
        result[key].append(item["technical_inspection_suggest"])

    # 字串合併（使用、）
    technical_inspection_item_dict = {k: "、".join(v) for k, v in result.items()}
    audit_session_year_resp = await get_audit_session_year(audit_session_id)
    year = audit_session_year_resp.get("year")
    # 1. 拿取該稽核場次的技術檢測填寫資料
    async with get_gql_client() as c:
        technical_inspections_resp = await c.execute(
            "app/audit_report_generator/gql/get_technical_inspection_by_audit_session_id.gql",
            {"year": year},
        )
    for technical_inspection_category in technical_inspections_resp.get(
        "technical_inspection_category", []
    ):
        content = ""
        for technical_inspection_item in technical_inspection_category.get(
            "technical_inspection_items", []
        ):
            order = technical_inspection_item.get("order", "")
            item_name = technical_inspection_item.get("name", "")
            item_content = technical_inspection_item_dict.get(
                technical_inspection_item.get("id"), ""
            )

            content += f"{order}.{item_name}:{item_content}"
        technical_inspection_entry_objects.append(
            {
                "audit_session_id": audit_session_id,
                "content": content,
                "audit_form_category": technical_inspection_category.get("name"),
            }
        )

    return technical_inspection_entry_objects


async def upsert_audit_report_generator_service(
    objects: list,
) -> dict:
    """建立稽核報告產製"""
    async with get_gql_client() as c:

        create_audit_report_generators_resp = await c.execute(
            "app/audit_report_generator/gql/create_audit_report_generator_items.gql",
            {"objects": objects},
        )

    create_audit_report_generators = create_audit_report_generators_resp.get(
        "insert_audit_report_generator"
    )

    return create_audit_report_generators


async def check_audit_report_generator_item_status(
    id: UUID,
) -> AuditReporterGeneratorItemStatus:
    """確認是否有人正在編輯稽核報告產製項目"""
    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_audit_report_generator_query_string()

    async with get_flexible_gql_client() as client:
        audit_report_generator_items_resp = await client.execute(
            query_str, {"where": variables}
        )
    audit_report_generator_items = audit_report_generator_items_resp.get(
        "audit_report_generator", []
    )
    if not audit_report_generator_items:
        raise HTTPException(
            status_code=404, detail=f"找不到 ID 為 {id} 的稽核報告產製項目"
        )
    return audit_report_generator_items[0]


async def update_audit_reporter_generator_is_editable(
    obejct: dict,
) -> dict:
    """更新稽核報告產製項目編輯狀態"""
    async with get_gql_client() as c:

        update_audit_report_generator_item_resp = await c.execute(
            "app/audit_report_generator/gql/update_audit_report_generator_items.gql",
            {"objects": [obejct]},
        )
    update_audit_report_generator_item = update_audit_report_generator_item_resp.get(
        "insert_audit_report_generator"
    ).get("returning", [])

    return update_audit_report_generator_item[0]


async def generate_audit_report_generator_query_string() -> str:
    """
    程式碼產出query audit_report_generator gql
    """
    query_str = generate_get_query(
        table="audit_report_generator",
        fields=[
            "id",
            "audit_session_id",
            "dimension_id",
            "next_committees_id",
            "name",
            "content_category",
            "content",
            "note",
            "corrections_content",
            "audit_form_type",
            "phrase_name",
            "audit_form_category",
            "audit_code",
            "is_hiding",
            "is_editable",
            "editor_id",
            "editor_type",
            "order_num",
        ],
    )

    return query_str


async def get_audit_report_generator_items_service(
    audit_session_id: UUID,
) -> list[dict]:
    variables = {
        "audit_session_id": {"_eq": f"{audit_session_id}"},
        "audit_form_type": {"_eq": "onsite_audit"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_audit_report_generator_query_string()

    async with get_flexible_gql_client() as client:
        audit_report_generator_items_resp = await client.execute(
            query_str, {"where": variables}
        )

    return audit_report_generator_items_resp.get("audit_report_generator")


async def count_same_dimension_audit_report_generator_byaudit_session_id_by_dimension_id(
    audit_session_id: UUID, dimension_id: UUID
) -> int:
    """計算目前該改場次同構面發現的數量"""
    try:
        variables = {
            "audit_session_id": {"_eq": f"{audit_session_id}"},
            "dimension_id": {"_eq": f"{dimension_id}"},
            "is_deleted": {"_eq": False},
        }
        query_str = await generate_audit_report_generator_query_string()

        async with get_flexible_gql_client() as client:
            audit_report_generator_items_resp = await client.execute(
                query_str, {"where": variables}
            )
        return len(audit_report_generator_items_resp.get("audit_report_generator"))
    except Exception:
        raise
