import logging
from uuid import UUID

from fastapi import HTTPException, status

from app.helper.graphql.client import get_gql_client

from .schema import AuthorityData, AuthorityTypeData

logger = logging.getLogger(__name__)


async def get_authority_by_id(
    authority_id: UUID,
) -> AuthorityTypeData:
    """利用authority_id查詢authority相關資料
    Args:
        authority_id (UUID): 機關ID。
    Returns:
        dict:{
            id: 機關ID
            authority_name: 機關名稱
            authority_type: 機關類型
            highter_name: 上級機關名稱
            highter_authority_id: 上級機關id
            central_name: 中央機關名稱
            central_authority_id: 中央機關id
            email: 信箱
        }
    """
    try:
        async with get_gql_client() as c:
            authority_resp = await c.execute(
                "app/utils/gql/get_authority_by_id.gql",
                {
                    "id": authority_id,
                },
            )
        authority_name = authority_resp.get("authorities")[0].get("authority_name")
        authority_type = authority_resp.get("authorities")[0].get("type_name")
        highter_name = authority_resp.get("authorities")[0].get("highter_name")
        highter_authority_id = authority_resp.get("authorities")[0].get(
            "highter_authority_id"
        )
        central_name = authority_resp.get("authorities")[0].get("central_name")
        central_authority_id = authority_resp.get("authorities")[0].get(
            "central_authority_id"
        )
        email = authority_resp.get("authorities")[0].get("email")

        return {
            "authority_name": authority_name,
            "authority_type": authority_type,
            "highter_name": highter_name,
            "highter_authority_id": highter_authority_id,
            "central_name": central_name,
            "central_authority_id": central_authority_id,
            "email": email,
        }
    except Exception as e:
        logger.error(f"Error getting authorities name and type error: {e}")


async def get_authority_by_authority_name(authority_name: str) -> AuthorityData:
    """利用authority_name查詢authority相關資料
    Args:
        authority_name (str): 機關名稱。
    Returns:
        dict:{
            id: 機關ID
            authority_name: 機關名稱
            authority_type: 機關類型
            highter_name: 上級機關名稱
            central_name: 中央機關名稱
            email: 信箱
        }
    """
    try:
        async with get_gql_client() as c:
            authority_resp = await c.execute(
                "app/utils/gql/get_authority_by_authority_name.gql",
                {
                    "authority_name": authority_name,
                },
            )
        id = authority_resp.get("authorities")[0].get("id")
        authority_name = authority_resp.get("authorities")[0].get("authority_name")
        authority_type = authority_resp.get("authorities")[0].get("type_name")
        highter_name = authority_resp.get("authorities")[0].get("highter_name")
        central_name = authority_resp.get("authorities")[0].get("central_name")
        email = authority_resp.get("authorities")[0].get("email")
        return {
            "id": id,
            "authority_name": authority_name,
            "authority_type": authority_type,
            "highter_name": highter_name,
            "central_name": central_name,
            "email": email,
        }
    except Exception as e:
        logger.error(f"Error getting authorities name and type error: {e}")


async def get_authority_by_audit_session_id(audit_session_id: UUID) -> dict:
    """透過 audit_session 取得 authority"""

    try:
        async with get_gql_client() as c:
            audit_sesesion_resp = await c.execute(
                "app/utils/gql/get_audit_session.gql",
                {
                    "id": audit_session_id,
                },
            )
        audit_sesesion = audit_sesesion_resp.get("audit_sessions_by_pk")
        authority = audit_sesesion.get("authority")
        authority_name = authority.get("authority_name")
        email = authority.get("email")
        return {
            "email": email,
            "authority_name": authority_name,
        }
    except Exception as e:
        logger.error(f"Error getting authorities name and email error: {e}")


async def get_authority_by_email(email: str) -> AuthorityData:
    """利用 email 查詢authority相關資料
    Args:
        email (str): 機關信箱。
    Returns:
        dict:{
            id: 機關ID
            authority_name: 機關名稱
            authority_type: 機關類型
            highter_name: 上級機關名稱
            central_name: 中央機關名稱
            email: 信箱
        }
    """
    try:
        async with get_gql_client() as c:
            authority_resp = await c.execute(
                "app/utils/gql/get_authority_by_email.gql",
                {
                    "email": email,
                },
            )

        if not authority_resp.get("authorities"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="找不到對應的機關資料"
            )
        id = authority_resp.get("authorities")[0].get("id")
        authority_name = authority_resp.get("authorities")[0].get("authority_name")
        authority_type = authority_resp.get("authorities")[0].get("type_name")
        highter_name = authority_resp.get("authorities")[0].get("highter_name")
        central_name = authority_resp.get("authorities")[0].get("central_name")
        authority_email = authority_resp.get("authorities")[0].get("email")
        return {
            "id": id,
            "authority_name": authority_name,
            "authority_type": authority_type,
            "highter_name": highter_name,
            "central_name": central_name,
            "email": authority_email,
        }
    except Exception as e:
        logger.error(f"Error getting authorities name and type error: {e}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
