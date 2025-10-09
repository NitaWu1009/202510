import logging

from app.helper.graphql.client import get_gql_client

logger = logging.getLogger(__name__)


async def check_phrase_by_type_exists(name: str, code: str) -> dict | None:
    """
    檢查特定類型的詞彙是否存在

    Args:
        name: 詞彙名稱
        code: 詞彙類型 (dimension, committee_type, diet_type)

    Returns:
        詞彙資料，如果不存在則返回None
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/committee/gql/check_phrase_exists.gql",
                {"name": name, "code": code},
            )

        phrases = resp.get("phrases", [])
        return phrases[0] if phrases else None
    except Exception as e:
        logger.error(f"Error checking if phrase exists: {e}")
        return None


async def check_checklist_category_exists(name: str):
    """確認 checklist_category 是否存在"""
    return await check_phrase_by_type_exists(name, "checklist_category")


async def check_audit_score_category_exists(name: str):
    """確認 audit_score_category 是否存在"""
    return await check_phrase_by_type_exists(name, "audit_score_category")
