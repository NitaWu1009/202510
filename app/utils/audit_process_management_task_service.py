import logging
from uuid import UUID

from app.helper.graphql.client import get_flexible_gql_client
from app.utils.auto_generate_gql_service import generate_get_query

logger = logging.getLogger(__name__)


async def generate_audit_process_management_task_query_string() -> str:
    """
    程式碼產出query audit_process_management_task gql
    """
    query_str = generate_get_query(
        table="audit_process_management_task",
        fields=[
            "id",  # 管考作業id
            "year",  # 年度
            "audit_date",  # 管考日期
            "fill_date_from",  # 填寫日期起
            "fill_date_to",  # 填寫日期訖
            "on_site_audit_date",  # 稽核日期
            "authority_id",  # 機關id
            "authority_name",  # 機關名稱
            "highter_name",  # 上一級機關名稱
            "central_name",  # 中央機關名稱
            "audit_method",  # 稽核方式
            "audit_session_id",  # 稽核場次id
            "authority_oid",  # 機關名稱 oid
            "security_level",  # 資通安全責任等級
            "audit_category",  # 稽核類型
            "property_name",  # 屬性
            "audit_process_management_status_id",  # 最新的管考狀態 id
            "created_at",
            "updated_at",
            "deleted_at",
            "is_deleted",
            "authority_type_name",  # 機關屬性(資安法) - 主選項 (公務機關/特定非公務機關) -> authority.type_name
            "higher_oid",  # 上級機關名稱OID
            "central_oid",  # 中央機關名稱OID
            "num_of_not_filled",  # 未填寫
            "num_of_keep_trace",  # 持續追蹤
            "num_of_filled",  # 完成
            "authority_note",  # 對機關註解
        ],
    )

    return query_str


async def get_audit_process_management_tasks_service(id: UUID) -> list[dict]:

    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_audit_process_management_task_query_string()

    async with get_flexible_gql_client() as client:
        audit_process_management_tasks_resp = await client.execute(
            query_str, {"where": variables}
        )

    return audit_process_management_tasks_resp.get("audit_process_management_task")


async def generate_audit_process_management_status_query_string() -> str:
    """
    程式碼產出query audit_process_management_status gql
    """
    query_str = generate_get_query(
        table="audit_process_management_status",
        fields=[
            "id",  # 稽核管考狀態管理id
            "audit_session_id",  # 稽核場次id
            "admin_submit_date",  # 管理員送出日期
            "audited_agency_submit_date",  # 受稽機關送出日期
            "audited_superior_agency_submit_date",  # 受稽上級機關送出日期
            "audited_competent_authority_submit_date",  # 受稽主管機關送出日期
            "audited_superior_agency_review_status",  # 受稽上級機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            "audited_competent_authority_review_status",  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            "audited_process_status",  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成 4-上級幾管審核退回 5-主管機關審核退回
            "audit_process_management_task_id",  # 管考作業 id
            "created_at",  # 建立時間
            "updated_at",  # 更新時間
            "deleted_at",  # 軟刪除時間
            "is_deleted",  # 是否刪除
        ],
    )

    return query_str


async def get_audit_process_management_statuses_service(id: UUID) -> list[dict]:

    variables = {
        "id": {"_eq": f"{id}"},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_audit_process_management_status_query_string()

    async with get_flexible_gql_client() as client:
        audit_process_management_statuses_resp = await client.execute(
            query_str, {"where": variables}
        )

    return audit_process_management_statuses_resp.get("audit_process_management_status")


async def generate_audit_process_management_task_agencies_query_string() -> str:
    """
    程式碼產出query audit_process_management_task_agencies gql
    """
    query_str = generate_get_query(
        table="audit_process_management_task_agencies",
        fields=[
            "id",  # 管考聯絡人 id
            "audit_process_management_task_id",  # 管考作業id
            "authority_id",  # 稽核機關id
            "name",  # 機關聯絡人名稱
            "email",  # 機關聯絡人信箱
            "type",  # 機關類型 ex: authiorty-填寫機關、higher_authiorty-上級機關、central_authiorty-主管機關
            "user_id",  # 聯絡人的 id，null: 下方可自填姓名的聯絡人、 not null: 上方從 table user帶上來的主要聯絡人
            "created_at",  # 建立時間
            "updated_at",  # 更新時間
            "is_deleted",  # 是否軟刪除
            "deleted_at",  # 軟刪除時間
            "phone",  # 機關聯絡人電話
        ],
    )

    return query_str


async def get_audit_process_management_task_agencies_service_by_audit_process_management_task_id_agency_type(
    audit_process_management_task_id: UUID, agency_type: str
) -> list[dict]:

    variables = {
        "audit_process_management_task_id": {
            "_eq": f"{audit_process_management_task_id}"
        },
        "type": {"_eq": agency_type},
        "is_deleted": {"_eq": False},
    }
    query_str = await generate_audit_process_management_task_agencies_query_string()

    async with get_flexible_gql_client() as client:
        audit_process_management_task_agencies_resp = await client.execute(
            query_str, {"where": variables}
        )

    return audit_process_management_task_agencies_resp.get(
        "audit_process_management_task_agencies"
    )
