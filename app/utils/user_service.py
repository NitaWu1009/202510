import logging
from uuid import UUID

from app.helper.graphql.client import get_gql_client
from app.oidc.schema import UserSchema
from app.utils.authority_service import get_authority_by_id

from .audit_session_service import get_audit_session_by_id
from .schema import (
    AuditSessionOtherWorker,
    EffectiveUser,
    NextCommitteeData,
    NextObserverData,
    UserData,
    UserdimensionData,
)

logger = logging.getLogger(__name__)


async def get_committee_dimension(
    user_id: UUID,
) -> UserdimensionData:
    """利用user_id查詢next_committee類型
    Args:
        user_id (UUID): 用戶ID。
    Returns:
        dict:{
            dimension_name: 用戶類型名稱
            dimension_id: 用戶類型id
        }
    """
    try:
        async with get_gql_client() as c:
            committee_resp = await c.execute(
                "app/utils/gql/get_next_committee_dimension_by_id.gql",
                {
                    "id": user_id,
                },
            )
        dimension_name = (
            committee_resp.get("next_committees")[0].get("dimension").get("name")
        )
        dimension_id = (
            committee_resp.get("next_committees")[0].get("dimension").get("id")
        )
        return {"dimension_name": dimension_name, "dimension_id": dimension_id}
    except Exception as e:
        logger.error(f"Error getting next_committees user dimension: {e}")


async def get_observer_dimension(
    user_id: UUID,
) -> UserdimensionData:
    """observer用戶使用SSO登入，利用user.id查詢email，並使用email查詢next_observer構面類型
    Args:
        user_id (UUID): 用戶ID。
    Returns:
        dict:{
            dimension_name: 用戶類型名稱
            dimension_id: 用戶類型id
        }
    """
    try:
        user = await get_user_by_id(user_id)
        async with get_gql_client() as c:
            observer_obj = await c.execute(
                "app/utils/gql/get_observer_dimension_by_email.gql",
                {
                    "email": user.get("email"),
                },
            )
        dimension_name = (
            observer_obj.get("next_observers")[0].get("dimension").get("name")
        )
        dimension_id = observer_obj.get("next_observers")[0].get("dimension").get("id")
        return {"dimension_name": dimension_name, "dimension_id": dimension_id}
    except Exception as e:
        logger.error(f"Error getting observer user dimension: {e}")


async def get_observation_dimension(
    user_id: UUID,
) -> UserdimensionData:
    """observation用戶使用SSO登入，利用user.id查詢email，並使用email查詢next_committees構面類型
    Args:
        user_id (UUID): 用戶ID。
    Returns:
        dict:{
            dimension_name: 用戶類型名稱
            dimension_id: 用戶類型id
        }
    """
    try:
        user = await get_user_by_id(user_id)
        async with get_gql_client() as c:
            observation_resp = await c.execute(
                "app/utils/gql/get_observation_dimension_by_email.gql",
                {
                    "email": user.get("email"),
                },
            )
        dimension_name = (
            observation_resp.get("next_committees")[0].get("dimension").get("name")
        )
        dimension_id = (
            observation_resp.get("next_committees")[0].get("dimension").get("id")
        )
        return {"dimension_name": dimension_name, "dimension_id": dimension_id}
    except Exception as e:
        logger.error(f"Error getting observation user dimension: {e}")


async def get_committee_name_by_next_committee_id(
    next_committee_id: UUID,
) -> str:
    """利用next_committee_id查詢委員名稱
    Args:
        next_committee_id (UUID): 委員ID。
    Returns:
        str: 委員名稱。
    """
    try:
        async with get_gql_client() as c:
            committee_resp = await c.execute(
                "app/utils/gql/get_committee_name_by_next_committee_id.gql",
                {
                    "id": str(next_committee_id),
                },
            )
        return committee_resp.get("next_committees")[0].get("name")
    except Exception as e:
        logger.error(f"Error getting next_committees name by next committee id: {e}")


async def get_users_by_authority_id(authority_id: UUID) -> list[UserData]:
    """利用authority_id查詢該機關下的所有用戶ID
    Args:
        authority_id (UUID): 機關ID。
    Returns:
        list[UUID]: 用戶ID列表。
    """
    try:
        async with get_gql_client() as c:
            users_resp = await c.execute(
                "app/utils/gql/get_users_by_authority_id.gql",
                {
                    "authority_id": authority_id,
                },
            )
        return [
            {
                "id": str(user.get("id")),
                "username": user.get("username"),
                "nickname": user.get("nickname"),
                "email": user.get("email"),
                "phone_number": user.get("phone_number", ""),
            }
            for user in users_resp.get("user", [])
        ]
    except Exception as e:
        logger.error(f"Error getting users by authority id: {e}")
        return []


async def get_next_observer_by_next_observer_id_and_audit_session_id(
    next_observer_id: UUID, audit_session_id: UUID
) -> NextObserverData:
    """
    根據 next_observer_id 和 audit_session_id 取得 next_observer
    Args:
        next_observer_id
        audit_session_id 稽核場次
    Returns:
        NextObserverData
            id
            name。
    """
    try:
        async with get_gql_client() as c:
            audit_sessions_resp = await c.execute(
                "app/utils/gql/get_next_observer_by_next_observer_id_and_audit_session_id.gql",
                {
                    "next_observer_id": next_observer_id,
                    "audit_session_id": audit_session_id,
                },
            )

        audit_session = audit_sessions_resp.get("audit_sessions")[0]
        next_observer = audit_session.get("audit_session_next_observers")[0].get(
            "next_observer"
        )
        return {
            "id": str(next_observer.get("id")),
            "name": next_observer.get("name"),
        }
    except Exception as e:
        logger.error(
            f"Error getting next_observer by next_observer_id({next_observer_id}) and audit_session_id({audit_session_id}): {e}"
        )
        return {}


async def get_next_committee_by_next_committee_id_audit_session_id_and_type(
    next_committee_id: UUID, audit_session_id: UUID, type: str = "committee"
) -> NextCommitteeData:
    """
    根據 next_committee_id, type 和 audit_session_id 取得 next_committee
    Args:
        next_committee_id
        audit_session_id 稽核場次
        type: committee or visitor
    Returns:
        NextCommitteeData
            id
            name
            dimension_name 構面  or ""
    """
    try:
        async with get_gql_client() as c:
            audit_sessions_resp = await c.execute(
                "app/utils/gql/get_next_committee_by_next_observer_id_audit_session_id_and_type.gql",
                {
                    "next_committee_id": next_committee_id,
                    "audit_session_id": audit_session_id,
                    "type": type,
                },
            )

        audit_session = audit_sessions_resp.get("audit_sessions")[0]
        next_committee = audit_session.get("audit_session_next_committees")[0].get(
            "next_committee"
        )
        dimension_name = ""
        if next_committee.get("dimension"):
            dimension_name = next_committee.get("dimension").get("name", "")
        return {
            "id": str(next_committee.get("id")),
            "name": next_committee.get("name"),
            "dimension_name": dimension_name,
        }
    except Exception as e:
        logger.error(
            f"Error getting next_observer by next_observer_id({next_committee_id}) and audit_session_id({audit_session_id}): {e}"
        )
        return {}


async def get_audit_session_other_worker_by_audit_session_other_worker_id_audit_session_id(
    audit_session_other_worker_id: UUID, audit_session_id: UUID
) -> AuditSessionOtherWorker:
    """
    根據 audit_session_other_worker_id 和 audit_session_id 取得 audit_session_other_worker
    Args:
        audit_session_other_worker_id
        audit_session_id 稽核場次
    Returns:
        AuditSessionOtherWorker
            id
            email
            name
    """
    try:
        async with get_gql_client() as c:
            audit_sessions_resp = await c.execute(
                "app/utils/gql/get_audit_session_other_worker_by_audit_session_other_worker_id_audit_session_id.gql",
                {
                    "audit_session_other_worker_id": audit_session_other_worker_id,
                    "audit_session_id": audit_session_id,
                },
            )

        audit_session = audit_sessions_resp.get("audit_sessions")[0]
        audit_session_other_worker = audit_session.get("audit_session_other_workers")[0]

        return {
            "id": str(audit_session_other_worker.get("id")),
            "name": audit_session_other_worker.get("name"),
            "email": audit_session_other_worker.get("email"),
        }
    except Exception as e:
        logger.error(
            f"Error getting audit_session_other_worker by audit_session_other_worker_id({audit_session_other_worker_id}) and audit_session_id({audit_session_id}): {e}"
        )
        raise Exception()


async def get_next_committees_by_audit_session_id_type(
    audit_session_id: UUID, type: str
) -> list[NextCommitteeData]:
    """取得該場次所有出席的稽核委員 或 觀摩人員"""
    try:
        async with get_gql_client() as c:
            audit_sessions_resp = await c.execute(
                "app/utils/gql/get_next_committees_by_audit_session_id_type.gql",
                {
                    "audit_session_id": audit_session_id,
                    "type": type,
                },
            )

        audit_session = audit_sessions_resp.get("audit_sessions")[0]
        audit_session_next_committees = audit_session.get(
            "audit_session_next_committees"
        )

        next_committees = []
        for audit_session_next_committee in audit_session_next_committees:
            next_committee = audit_session_next_committee.get("next_committee")
            dimension_name = ""
            if next_committee.get("dimension"):
                dimension_name = next_committee.get("dimension").get("name", "")
            next_committees.append(
                {
                    "id": str(next_committee.get("id")),
                    "name": next_committee.get("name"),
                    "email": next_committee.get("email"),
                    "dimension_name": dimension_name,
                }
            )

        return next_committees
    except Exception as e:
        logger.error(
            f"Error getting next_committess by audit_session_id({audit_session_id}) and type({type}): {e}"
        )
        return {}


async def get_next_observers_by_audit_session_id(
    audit_session_id: UUID,
) -> list[NextObserverData]:
    """取得該場次所有出席的觀察員"""
    try:
        async with get_gql_client() as c:
            audit_sessions_resp = await c.execute(
                "app/utils/gql/get_next_observers_by_audit_session_id.gql",
                {
                    "audit_session_id": audit_session_id,
                },
            )

        audit_session = audit_sessions_resp.get("audit_sessions")[0]
        audit_session_next_observers = audit_session.get("audit_session_next_observers")

        next_observers = []
        for audit_session_next_observer in audit_session_next_observers:
            next_observer = audit_session_next_observer.get("next_observer")

            next_observers.append(
                {
                    "id": str(next_observer.get("id")),
                    "name": next_observer.get("name"),
                    "email": next_observer.get("email"),
                }
            )

        return next_observers
    except Exception as e:
        logger.error(
            f"Error getting next_committess by audit_session_id({audit_session_id}) and type({type}): {e}"
        )
        return {}


async def get_participents_by_audit_session_id(audit_session_id: UUID) -> dict:
    """根據 audit_session_id 取出所有參與稽核的參加者"""
    participents = {
        "next_committees": [],
        "next_committee_visitors": [],
        "next_observers": [],
    }
    try:
        participents["next_committees"] = (
            await get_next_committees_by_audit_session_id_type(
                audit_session_id=audit_session_id, type="committee"
            )
        )
        participents["next_committee_visitors"] = (
            await get_next_committees_by_audit_session_id_type(
                audit_session_id=audit_session_id, type="visitor"
            )
        )
        participents["next_observers"] = await get_next_observers_by_audit_session_id(
            audit_session_id=audit_session_id
        )

        return participents
    except Exception as e:
        logger.error(
            f"Error getting participents by audit_session_id({audit_session_id}): {e}"
        )
        return participents


async def get_next_committee_by_id(id: UUID) -> NextCommitteeData:
    """取得該場次出席的稽核委員 或 觀摩人員"""
    try:
        async with get_gql_client() as c:
            next_committees_resp = await c.execute(
                "app/utils/gql/get_next_committee_by_id.gql",
                {
                    "id": id,
                },
            )

        next_committee = next_committees_resp.get("next_committees")[0]

        dimension_name = ""
        if next_committee.get("dimension"):
            dimension_name = next_committee.get("dimension").get("name", "")
        return {
            "id": next_committee.get("id"),
            "name": next_committee.get("name"),
            "email": next_committee.get("email"),
            "dimension_name": dimension_name,
            "authority_id": next_committee.get("authority_id"),
        }
    except Exception as e:
        logger.error(f"Error getting next_committee by id({id}): {e}")
        return {}


async def get_next_observer_by_id(id: UUID) -> NextObserverData:
    """取得該場次出席的觀察員"""
    try:
        async with get_gql_client() as c:
            next_observers_resp = await c.execute(
                "app/utils/gql/get_next_observer_by_id.gql",
                {
                    "id": id,
                },
            )

        next_observer = next_observers_resp.get("next_observers")[0]

        return {
            "id": next_observer.get("id"),
            "name": next_observer.get("name"),
            "email": next_observer.get("email"),
        }
    except Exception as e:
        logger.error(f"Error getting next_observer by id({id}): {e}")
        return {}


async def get_user_by_id(id: UUID) -> UserData:
    """取得該場次出席的 User"""
    try:
        async with get_gql_client() as c:
            user_resp = await c.execute(
                "app/utils/gql/get_user_by_id.gql",
                {
                    "id": id,
                },
            )

        user = user_resp.get("user_by_pk")

        return {
            "id": user.get("id"),
            "name": user.get("nickname"),
            "email": user.get("email"),
            "phone_number": user.get("phone_number"),
            "authority_id": user.get("authority_id"),
        }
    except Exception as e:
        logger.error(f"Error getting user by id({id}): {e}")
        return {}


async def get_users_by_emails(emails: list[str]) -> list[UserData]:
    """根據 next_observrs or next_committees的信箱去取 users"""
    try:
        async with get_gql_client() as c:
            users_resp = await c.execute(
                "app/utils/gql/get_users_by_emails.gql",
                {
                    "emails": emails,
                },
            )

        results = users_resp.get("user")

        users = []
        for result in results:
            users.append(
                {
                    "id": str(result.get("id")),
                    "name": result.get("nickname"),
                    "email": result.get("email"),
                    "phone_number": result.get("phone_number"),
                }
            )

        return users
    except Exception as e:
        logger.error(f"Error getting users by emails({emails}): {e}")
        return []


async def get_effective_user_list(
    user: UserSchema, audit_session_id: UUID, page_type: str
) -> list[EffectiveUser]:
    if page_type not in ["committee", "observer", "observation"]:
        raise ValueError(f"不支援的 page_type: {page_type}")

    if user.is_admin:
        if page_type in ["observer", "observation"]:
            obj = await get_participents_by_audit_session_id(audit_session_id)
            key = (
                "next_observers"
                if page_type == "observer"
                else "next_committee_visitors"
            )

            results = obj.get(key)
            emails = [result.get("email", "") for result in results]

            return await get_users_by_emails(emails)
        else:
            return await get_next_committees_by_audit_session_id_type(
                audit_session_id=audit_session_id,
                type="committee",
            )
    return [{"id": user.id, "name": user.nickname, "email": user.email}]


async def get_effective_user(
    audit_session_id, queried_user_id: UUID, page_type: str
) -> EffectiveUser:
    """根據"""
    if page_type not in ["committee", "observer", "observation"]:
        raise ValueError(f"不支援的 page_type: {page_type}")

    audit_session = await get_audit_session_by_id(audit_session_id)

    if page_type in ["observer", "observation"]:
        result = await get_user_by_id(queried_user_id)
    else:
        result = await get_next_committee_by_id(queried_user_id)
    authority = await get_authority_by_id(authority_id=result.get("authority_id"))
    return {
        "id": result.get("id"),
        "name": result.get("name"),
        "email": result.get("email"),
        "authority_name": authority.get("authority_name"),
        "on_site_audit_date": audit_session.get("on_site_audit_date"),
    }


async def get_all_user() -> dict:

    async with get_gql_client() as c:
        users_resp = await c.execute(
            "app/utils/gql/get_all_users.gql",
            {},
        )

    results = users_resp.get("user")

    user_obj = {item["id"]: item for item in results}

    return user_obj
