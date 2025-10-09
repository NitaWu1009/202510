import logging
from datetime import date
from uuid import UUID

from fastapi import HTTPException, status

from app.helper.graphql.client import get_gql_client

from .schema import (
    AuditSessionAuthoirtyData,
    AuditSessionData,
    AuditSessionIsSelectedUserData,
    AuditSessionMailData,
    AuditSessionYearData,
)

logger = logging.getLogger(__name__)


async def get_audit_session_year(
    audit_session_id: UUID,
) -> AuditSessionYearData:
    """利用audit_session_id查詢受稽稽核場次 年度
    Args:
        audit_session_id (UUID): 受稽機關場次ID。
    Returns:
        dict:{
            year(int): 年度。
        }
    """
    try:
        async with get_gql_client() as c:
            audit_session_resp = await c.execute(
                "app/audit_session_notifications/gql/get_audit_session.gql",
                {"id": str(audit_session_id)},
            )
        audit_session = audit_session_resp.get("audit_sessions_by_pk")

        # 回傳受稽機關場次年度
        on_site_audit_date = audit_session.get("on_site_audit_date")
        audit_session_year = date.fromisoformat(on_site_audit_date)
        return {
            "year": audit_session_year.year,
            "on_site_audit_date": on_site_audit_date,
        }
    except Exception as e:
        logger.error(f"Error getting audit session year: {e}")


async def get_audit_session_by_id(
    id: UUID,
) -> AuditSessionData:
    """利用 id查詢受稽稽核場次 機關名稱 實地稽核日期
    Args:
        id (UUID): 受稽機關場次ID。
    Returns:
        dict:{
            on_site_audit_date(date): 稽核日期,
            authority_name: 機關名稱
        }
    """
    try:
        async with get_gql_client() as c:
            audit_session_resp = await c.execute(
                "app/audit_session_notifications/gql/get_audit_session.gql",
                {"id": str(id)},
            )
        audit_session = audit_session_resp.get("audit_sessions_by_pk")

        # 回傳受稽機關場次年度
        on_site_audit_date = audit_session.get("on_site_audit_date")
        authority_name = audit_session.get("authority").get("authority_name", "")
        auditor_email = audit_session.get("auditor").get("email", "")
        return {
            "authority_name": authority_name,
            "on_site_audit_date": on_site_audit_date,
            "auditor_email": auditor_email,
        }
    except Exception as e:
        logger.error(f"Error getting audit session: {e}")


async def get_audit_session_authority_type(
    audit_session_id: UUID,
) -> AuditSessionAuthoirtyData:
    """利用audit_session_id查詢機關類型
    Args:
        audit_session_id (UUID): 受稽機關場次ID。
    Returns:
        dict:{
            authority_type: 受稽機關類型。
            authority_is_industry: 是否為工控。
            authority_is_tech: 是否為技檢。
        }
    """
    try:
        async with get_gql_client() as c:
            audit_session_resp = await c.execute(
                "app/utils/gql/get_audit_session.gql",
                {"id": str(audit_session_id)},
            )
        audit_session = audit_session_resp.get("audit_sessions_by_pk")

        # 回傳受稽機關類型ex. 公務機關及非特定公務機關
        authority_type = audit_session.get("authority").get("type_name")
        authority_is_industry = audit_session.get("is_industry_control")
        authority_is_tech = audit_session.get("is_tech_inspection")
        return {
            "authority_type": authority_type,
            "authority_is_industry": authority_is_industry,
            "authority_is_tech": authority_is_tech,
        }
    except Exception as e:
        logger.error(f"Error getting audit session authority type dimension: {e}")


async def get_audit_session_observers(
    audit_session_id: UUID,
) -> list:
    """利用audit_session_id查詢觀察員列表
    Args:
        audit_session_id (UUID): 受稽機關場次ID。
    Returns:
        next_observers(list): 觀察員列表
    """
    try:
        observer_list = []
        async with get_gql_client() as c:
            audit_session_observers_resp = await c.execute(
                "app/utils/gql/get_audit_session_observers_by_audit_session_id.gql",
                {"audit_session_id": str(audit_session_id)},
            )
        audit_session_next_observers = audit_session_observers_resp.get(
            "audit_session_next_observers"
        )

        # 回傳受稽稽核場次觀察員列表
        for audit_session_next_observer in audit_session_next_observers:
            observer_list.append(
                {
                    "id": audit_session_next_observer.get("next_observer").get("id"),
                    "name": audit_session_next_observer.get("next_observer").get(
                        "name"
                    ),
                }
            )

        return observer_list
    except Exception as e:
        logger.error(f"Error getting audit session next observer list: {e}")


async def get_audit_session_is_selected_user_count(
    audit_session_id: UUID,
) -> AuditSessionIsSelectedUserData:
    """利用audit_session_id查詢所有有意願參加稽核場次的人數
    Args:
        audit_session_id (UUID): 受稽機關場次ID。
    Returns:
        dict:{
            committee_users(int): 稽核場次的委員
        }
    """
    try:
        committee_users = 0
        async with get_gql_client() as c:
            audit_session_is_attend_resp = await c.execute(
                "app/utils/gql/get_audit_session_is_attend_user_count.gql",
                {"audit_session_id": str(audit_session_id)},
            )
        audit_session_next_committees = audit_session_is_attend_resp.get(
            "audit_sessions"
        )

        # 回傳該受稽稽核場次參加人數
        if audit_session_next_committees:
            committee_users = (
                audit_session_next_committees[0]
                .get("audit_session_next_committees_aggregate")
                .get("aggregate")
                .get("count")
            )

        return {"committee_users": committee_users}
    except Exception as e:
        logger.error(f"Error getting audit session committee_users: {e}")


async def get_audit_session_mail_detail_by_audit_session_id(
    audit_session_id: UUID,
) -> AuditSessionMailData:
    """利用audit_session_id查詢受稽機關通知信的截止日期 over_date
    Args:
        audit_session_id (UUID): 受稽機關場次ID。
    Returns:
        dict:{
            id: audit_session_mail.id
            over_date(date): 受稽機關填寫結束日期
            attachments: list[str] 附件的陣列
        }
    """
    async with get_gql_client() as c:
        audit_session_mail_resp = await c.execute(
            "app/utils/gql/get_audit_session_mail_and_attachments_by_audit_session_id.gql",
            {"audit_session_id": str(audit_session_id)},
        )
    audit_session_mails = audit_session_mail_resp.get("audit_session_mails")

    if not audit_session_mails:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="找不到受稽機關截止日期和附件",
        )
    audit_session_mail = audit_session_mails[0]

    over_date = audit_session_mail.get("over_date")
    audit_session_mail_attachments = audit_session_mail.get(
        "audit_session_mail_attachments", []
    )
    attachments = [
        attachment.get("fpath") for attachment in audit_session_mail_attachments
    ]
    return {"over_date": over_date, "attachments": attachments}
