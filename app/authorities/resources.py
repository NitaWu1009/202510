import logging
from uuid import UUID

from fastapi import HTTPException, status

from app.helper.graphql.client import get_gql_client

from .schema import RecommenderType

AUTHORITIES_HEADERS = [
    "機關名稱",
    "機關OID",
    "上級機關名稱",
    "中央目的事業主管機關名稱",
    "上一級機關名稱",
    "是否為關鍵基礎設施提供者或業務涉及關鍵基礎設施事項",
    "關鍵基礎設施八大領域",
    "異動註記",
    "屬性",
    "次屬性",
    "資通安全責任等級",
    "公務機關/特定非公務機關",
    "提報機關名稱",
    "機關關鍵字",
    "機關信箱",
    "是否發送推薦委員",
    "是否發送推薦觀察員",
    "狀態",
    "新所屬機關",
]

INFRASTRUCTURES = [
    "能源",
    "水資源",
    "通訊傳播",
    "交通",
    "銀行與金融",
    "緊急救援與醫院",
    "中央與地方政府機關",
    "高科技園區",
]
LEVELS = ["A", "B", "C", "D", "E"]
AGENCIES = ["公務機關", "特定非公務機關"]
PROPERTY_NAMES = [
    "中央機關",
    "地方機關",
    "公營事業",
    "財團法人(屬政府捐助50%以下者)",
    "財團法人(屬政府捐助超過50%者)",
    "財團法人(屬政府捐助50%以下，但為主管機關加強監督之財團法人)",
    "財團法人(屬日本撤退臺灣接收其所遺留財產而成立者)",
    "民間",
]

logger = logging.getLogger(__name__)


async def check_authority_exists(authority_id: UUID):
    """確認 機關id 是否存在"""
    async with get_gql_client() as c:
        result = await c.execute(
            "app/authorities/gql/get_authority_by_id.gql", {"id": authority_id}
        )
        authority = result["authorities_by_pk"]
    if not authority:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Authority not found.")
    return authority


async def get_agency_by_id(id: UUID):
    """取得 agency"""
    async with get_gql_client() as c:
        result = await c.execute("app/authorities/gql/get_agency_by_id.gql", {"id": id})
        agencies = result["phrases"]
    if not agencies:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agency not found.")
    return agencies[0]


async def get_authorities_recommender(recommender_type: RecommenderType):
    """取得要推薦稽核人員/觀察員的機關"""
    query = {"is_active": {"_eq": True}, "status": {"_eq": "運作中"}}
    if recommender_type == RecommenderType.committee:
        query.update(
            {
                "need_send_recommend_committee": {"_eq": True},
            }
        )
    elif recommender_type == RecommenderType.observer:
        query.update(
            {
                "need_send_recommend_observer": {"_eq": True},
            }
        )
    async with get_gql_client() as c:
        result = await c.execute(
            "app/authorities/gql/get_authorities_by_conditions.gql", {"where": query}
        )
        return result["authorities"]


async def insert_authority_inquiries_access_code(
    recommender_inquiries_id: UUID,
    next_year: int,
    authority_id: UUID,
    code: str,
    expired_at,
    updated_by: str,
    recommender_type: RecommenderType,
) -> dict:
    """
    將存取碼插入資料庫

    Args:
        recommender_observer_inquiries_id: 委員推薦信ID
        committee_id: 委員ID
        code: 存取碼
        expired_at: 過期時間

    Returns:
        插入的存取碼記錄
    """

    gql_path = "app/committee/gql/insert_committee_inquiries.gql"
    access_code_data = {
        "recommender_committee_inquiries_id": recommender_inquiries_id,
        "code": code,
        "expired_at": expired_at.isoformat(),
    }
    if recommender_type == RecommenderType.observer:
        gql_path = "app/observer/gql/insert_recommender_inquiries.gql"
        access_code_data = {
            "recommender_observer_inquiries_id": recommender_inquiries_id,
            "code": code,
            "expired_at": expired_at.isoformat(),
        }
    try:

        async with get_gql_client() as client:
            await client.execute(
                gql_path,
                {
                    "object": {
                        "authority_id": authority_id,
                        "year": next_year,
                        "id": recommender_inquiries_id,
                        "updated_by": updated_by,
                    }
                },
            )
            await client.execute(
                "app/committee/gql/insert_access_code.gql",
                {"object": access_code_data},
            )

    except Exception as e:
        logger.error(f"Error inserting access code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to insert access code",
        )
