import logging
from uuid import UUID

from app.helper.graphql.client import get_flexible_gql_client
from app.utils.auto_generate_gql_service import generate_get_query

logger = logging.getLogger(__name__)


async def generate_social_engineering_exercise_management_query_string() -> str:
    """
    程式碼產出社交工程演練管理 query social_engineering_exercise_management gql
    """
    query_str = generate_get_query(
        table="social_engineering_exercise_management",
        fields=[
            "id",  # 社交工程演練管理 id
            "social_engineering_year",  # 社交工程年度
            "authority_id",  # 機關id
            "authority_type",  # 機關類別 ex公務機關 或 特定非公務機關
            "authority_name",  # 機關名稱
            "send_mail_at",  # 寄信時間
            "last_filled_date",  # 最後填寫日期
            "expected_fill_count",  # 應填次數
            "actual_fill_count",  # 已填次數
            "is_fully_completed",  # 本年度已達填報標準
            "fill_start_date",  # 開始可填寫的日期
            "fill_end_date",  # 結束可填寫的日期
            "created_at",  # 建立時間
            "updated_at",  # 更新時間
            "deleted_at",  # 軟刪除時間
            "is_deleted",  # 是否軟刪除
        ],
    )

    return query_str


async def get_social_engineering_exercise_management_service(id: UUID) -> list[dict]:

    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_social_engineering_exercise_management_query_string()

    async with get_flexible_gql_client() as client:
        social_engineering_exercise_management_resp = await client.execute(
            query_str, {"where": variables}
        )

    return social_engineering_exercise_management_resp.get(
        "social_engineering_exercise_management"
    )
