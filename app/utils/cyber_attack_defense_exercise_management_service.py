import logging
from uuid import UUID

from app.helper.graphql.client import get_flexible_gql_client
from app.utils.auto_generate_gql_service import generate_get_query

logger = logging.getLogger(__name__)


async def generate_cyber_attack_defense_exercise_management_query_string() -> str:
    """
    程式碼產出網路攻防演練管理總表 query cyber_attack_defense_exercise_management gql
    """
    query_str = generate_get_query(
        table="cyber_attack_defense_exercise_management",
        fields=[
            "id",  # 主鍵 ID
            "year",  # 年度
            "authority_name",  # 機關名稱
            "type_name",  # 機關別
            "authority_id",  # 機關 id
            "fill_start_date",  # 填寫起始日
            "fill_end_date",  # 填寫截止日
            "fill_status",  # 是否已完成填寫
            "fill_date",  # 實際填寫日
            "mail_sent_at",  # 寄信時間
            "last_submit_at",  # 最後送出時間
            "created_at",  # 建立時間
            "updated_at",  # 更新時間
            "is_deleted",  # 是否已刪除
            "exercise_type",  # 演練類型: 0-實兵演練+社交工程演練 1-實兵演練
        ],
    )

    return query_str


async def get_cyber_attack_defense_exercise_management_service(id: UUID) -> list[dict]:

    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_cyber_attack_defense_exercise_management_query_string()

    async with get_flexible_gql_client() as client:
        cyber_attack_defense_exercise_management_resp = await client.execute(
            query_str, {"where": variables}
        )

    return cyber_attack_defense_exercise_management_resp.get(
        "cyber_attack_defense_exercise_management"
    )
