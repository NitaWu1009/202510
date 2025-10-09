import logging
from typing import List

logger = logging.getLogger(__name__)


async def create_audit_details_for_authorities(
    client, report_id: str, authority_id_list: List[str]
) -> None:
    """
    為指定的被稽核機關建立稽核詳細資料結構

    Args:
        client: GraphQL 客戶端
        report_id: 稽核報告 ID
        authority_id_list: 被稽核機關 ID 清單
    """
    try:
        # 查詢機關資訊
        authorities_result = await client.execute(
            "app/second_party_audit_report_management/gql/get_authorities.gql",
            {"authority_ids": authority_id_list},
        )
        authorities = authorities_result.get("authorities", [])

        if not authorities:
            logger.warning(f"找不到指定的機關資料: {authority_id_list}")
            return

        # 1. 建立受稽核非公務機關基礎資料
        audited_orgs_objects = []
        for authority in authorities:
            audited_orgs_objects.append(
                {
                    "second_party_audit_report_id": report_id,
                    "authority_id": authority["id"],
                    "authority_name": authority["authority_name"],
                    "improvement_completed": False,
                    "is_deleted": False,
                }
            )

        if audited_orgs_objects:
            await client.execute(
                "app/second_party_audit_report/gql/create_nonpublic_orgs_for_authorities.gql",
                {"objects": audited_orgs_objects},
            )
            logger.info(f"已建立 {len(audited_orgs_objects)} 筆受稽核非公務機關資料")

        # 2. 建立改善事項彙整基礎結構 (預設空白，供後續填寫)
        improvement_items_objects = []
        for authority in authorities:
            improvement_items_objects.append(
                {
                    "second_party_audit_report_id": report_id,
                    "authority_id": authority["id"],
                    "audit_dimension": "",
                    "improvement_items": "",
                    "audit_code": "",
                    "corrective_action": "",
                    "order_num": 1,
                    "is_deleted": False,
                }
            )

        if improvement_items_objects:
            await client.execute(
                "app/second_party_audit_report/gql/create_improvement_summaries_for_authorities.gql",
                {"objects": improvement_items_objects},
            )
            logger.info(f"已建立 {len(improvement_items_objects)} 筆改善事項彙整資料")

        # 3. 建立改善期程規劃基礎結構
        improvement_schedules_objects = []
        for authority in authorities:
            improvement_schedules_objects.append(
                {
                    "second_party_audit_report_id": report_id,
                    "authority_id": authority["id"],
                    "authority_name": authority["authority_name"],
                    "improvement_completed": False,
                    "item_count": 0,
                    "is_deleted": False,
                }
            )

        if improvement_schedules_objects:
            await client.execute(
                "app/second_party_audit_report/gql/create_improvement_schedules_for_authorities.gql",
                {"objects": improvement_schedules_objects},
            )
            logger.info(
                f"已建立 {len(improvement_schedules_objects)} 筆改善期程規劃資料"
            )

    except Exception as e:
        logger.error(f"建立稽核詳細資料失敗: {str(e)}")
        raise Exception(f"建立稽核詳細資料失敗: {str(e)}")


async def sync_authorities_for_report(
    client, report_id: str, new_authority_ids: List[str]
) -> None:
    """
    同步稽核報告的機關清單，動態新增或移除相關資料

    Args:
        client: GraphQL 客戶端
        report_id: 稽核報告 ID
        new_authority_ids: 新的機關 ID 清單
    """
    try:
        # 1. 查詢現有的機關資料
        existing_result = await client.execute(
            "app/second_party_audit_report/gql/get_existing_authorities_by_report.gql",
            {"report_id": report_id},
        )

        existing_authorities = set()
        for table_data in existing_result.values():
            if isinstance(table_data, list):
                for item in table_data:
                    if "authority_id" in item:
                        existing_authorities.add(item["authority_id"])

        new_authorities = set(new_authority_ids)

        # 2. 找出需要新增和移除的機關
        authorities_to_add = new_authorities - existing_authorities
        authorities_to_remove = existing_authorities - new_authorities

        logger.info(
            f"機關同步 - 新增: {authorities_to_add}, 移除: {authorities_to_remove}"
        )

        # 3. 軟刪除移除的機關相關資料
        if authorities_to_remove:
            await client.execute(
                "app/second_party_audit_report/gql/soft_delete_authorities_data.gql",
                {"report_id": report_id, "authority_ids": list(authorities_to_remove)},
            )
            logger.info(f"已軟刪除 {len(authorities_to_remove)} 個機關的相關資料")

        # 4. 為新增的機關建立基礎資料
        if authorities_to_add:
            await create_audit_details_for_authorities(
                client, report_id, list(authorities_to_add)
            )
            logger.info(f"已為 {len(authorities_to_add)} 個新機關建立基礎資料")

    except Exception as e:
        logger.error(f"同步機關清單失敗: {str(e)}")
        raise Exception(f"同步機關清單失敗: {str(e)}")


async def update_all_audit_details(
    client,
    audited_orgs: list,
    improvement_items: list,
    audit_dimensions: list,
    improvement_schedules: list,
) -> dict:
    """
    批量更新所有稽核詳細資料

    Args:
        client: GraphQL 客戶端
        audited_orgs: 受稽核非公務機關資料
        improvement_items: 改善事項彙整資料
        audit_dimensions: 稽核構面內容資料
        improvement_schedules: 改善期程規劃資料

    Returns:
        dict: 更新結果統計
    """
    try:
        # 先清理現有資料 - 對於有 order_num 的表格，需要軟刪除現有記錄
        if (
            audited_orgs
            or improvement_items
            or audit_dimensions
            or improvement_schedules
        ):
            report_id = None
            authority_ids = set()

            # 從資料中提取 report_id 和 authority_ids
            for org in audited_orgs:
                report_id = org.get("second_party_audit_report_id")
                authority_ids.add(org.get("authority_id"))

            for item in improvement_items:
                if not report_id:
                    report_id = item.get("second_party_audit_report_id")
                authority_ids.add(item.get("authority_id"))

            for dimension in audit_dimensions:
                if not report_id:
                    report_id = dimension.get("second_party_audit_report_id")

            for schedule in improvement_schedules:
                if not report_id:
                    report_id = schedule.get("second_party_audit_report_id")
                authority_ids.add(schedule.get("authority_id"))

            # 軟刪除相關的現有資料
            if report_id and authority_ids:
                await client.execute(
                    "app/second_party_audit_report/gql/soft_delete_authorities_data.gql",
                    {
                        "report_id": report_id,
                        "authority_ids": list(authority_ids),
                    },
                )
                logger.info(
                    f"已軟刪除 report_id: {report_id}, authority_ids: {list(authority_ids)} 的現有資料"
                )

            # 對於稽核構面內容（不依賴 authority_id），需要單獨處理
            if audit_dimensions and report_id:
                await client.execute(
                    "app/second_party_audit_report/gql/delete_audit_contents_by_report.gql",
                    {"report_id": report_id},
                )
                logger.info(f"已刪除 report_id: {report_id} 的稽核構面內容資料")

        # 執行批量更新稽核詳細資料
        result = await client.execute(
            "app/second_party_audit_report/gql/update_all_subtables.gql",
            {
                "nonpublic_orgs": audited_orgs,
                "improvement_summaries": improvement_items,
                "contents": audit_dimensions,
                "improvement_schedules": improvement_schedules,
            },
        )

        # 收集更新結果統計
        updated_counts = {
            "audited_organizations": result.get(
                "insert_second_party_audit_nonpublic_orgs", {}
            ).get("affected_rows", 0),
            "improvement_items": result.get(
                "insert_second_party_audit_improvement_summary", {}
            ).get("affected_rows", 0),
            "audit_dimensions": result.get(
                "insert_second_party_audit_contents", {}
            ).get("affected_rows", 0),
            "improvement_schedules": result.get(
                "insert_second_party_audit_improvement_schedule", {}
            ).get("affected_rows", 0),
        }

        logger.info(f"稽核詳細資料更新結果: {updated_counts}")
        return updated_counts

    except Exception as e:
        logger.error(f"批量更新稽核詳細資料失敗: {str(e)}")
        raise e


def prepare_audited_orgs_data(report_id: str, audited_orgs_input: list) -> list:
    """
    準備受稽核非公務機關資料

    Args:
        report_id: 稽核報告 ID
        audited_orgs_input: 輸入的受稽核機關資料

    Returns:
        list: 格式化後的資料
    """
    audited_orgs_objects = []

    for org in audited_orgs_input:
        org_data = {
            "second_party_audit_report_id": report_id,
            "authority_id": str(org.authority_id),
            "authority_name": org.authority_name,
            "audit_start_date": org.audit_start_date,
            "audit_end_date": org.audit_end_date,
            "improvement_completed": org.improvement_completed,
            "info_security_duty_level": org.info_security_duty_level,
            "managed_identity": org.managed_identity,
            "is_deleted": False,
        }
        # 全量更新模式：不處理個別記錄的 ID
        audited_orgs_objects.append(org_data)

    return audited_orgs_objects


def prepare_improvement_items_data(
    report_id: str, improvement_items_input: list
) -> list:
    """
    準備改善事項彙整資料

    Args:
        report_id: 稽核報告 ID
        improvement_items_input: 輸入的改善事項資料

    Returns:
        list: 格式化後的資料
    """
    improvement_items_objects = []

    for item in improvement_items_input:
        item_data = {
            "second_party_audit_report_id": report_id,
            "authority_id": str(item.authority_id),
            "audit_dimension": item.audit_dimension,
            "improvement_items": item.improvement_items,
            "audit_code": item.audit_code,
            "corrective_action": item.corrective_action,
            "estimated_completion_date": item.estimated_completion_date,
            "order_num": item.order_num,
            "is_deleted": False,
        }
        # 全量更新模式：不處理個別記錄的 ID
        improvement_items_objects.append(item_data)

    return improvement_items_objects


def prepare_audit_dimensions_data(report_id: str, audit_dimensions_input: list) -> list:
    """
    準備稽核構面內容資料

    Args:
        report_id: 稽核報告 ID
        audit_dimensions_input: 輸入的稽核構面資料

    Returns:
        list: 格式化後的資料
    """
    audit_dimensions_objects = []

    for dimension in audit_dimensions_input:
        dimension_data = {
            "second_party_audit_report_id": report_id,
            "audit_dimension": dimension.audit_dimension,
            "audit_content": dimension.audit_content,
            "order_num": dimension.order_num,
            "is_deleted": False,
        }
        # 全量更新模式：不處理個別記錄的 ID
        audit_dimensions_objects.append(dimension_data)

    return audit_dimensions_objects


def prepare_improvement_schedules_data(
    report_id: str, improvement_schedules_input: list
) -> list:
    """
    準備改善期程規劃資料

    Args:
        report_id: 稽核報告 ID
        improvement_schedules_input: 輸入的改善期程資料

    Returns:
        list: 格式化後的資料
    """
    improvement_schedules_objects = []

    for schedule in improvement_schedules_input:
        schedule_data = {
            "second_party_audit_report_id": report_id,
            "authority_id": str(schedule.authority_id),
            "authority_name": schedule.authority_name,
            "improvement_completed": schedule.improvement_completed,
            "item_count": schedule.item_count,
            "item_target_year": schedule.item_target_year,
            "item_target_month": schedule.item_target_month,
            "is_deleted": False,
        }
        # 全量更新模式：不處理個別記錄的 ID
        improvement_schedules_objects.append(schedule_data)

    return improvement_schedules_objects
