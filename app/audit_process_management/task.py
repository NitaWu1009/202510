"""
負責處理管考作業頁面的商業邏輯
"""

import logging
import math
from datetime import date
from uuid import UUID

from fastapi import HTTPException, status
from markupsafe import Markup

from app.audit_email.resources import fill_callback_url
from app.helper.graphql.client import get_gql_client
from app.utils.authority_service import (
    get_authority_by_authority_name,
    get_authority_by_id,
)
from app.utils.cronjob_service import (
    create_audit_control_review_reminder_mail_schedule_job,
)
from app.utils.email_sender import send_email
from app.utils.schema import AuditFormType, ReviewType, UserRole
from app.utils.user_service import get_users_by_authority_id

from .mail import (
    send_agree_notification_to_authority,
    send_competent_notification_to_authority,
    send_superior_notification_to_authority,
)
from .schema import (
    Agency,
    AuditControlTaskInfo,
    AuditProcessManagementImprovementEntry,
    AuditProcessManagementStatus,
    AuditProcessManagementTask,
    AuditProcessManagementTaskActionResponse,
    AuditProcessManagementTaskRecord,
    AuditReportGeneratorItem,
    CreatingAuditProcessManagementImprovementEntry,
    CreatingAuditProcessManagementTask,
    GetAuditProcessManagementImprovementEntryHistoryDataResponse,
    GetAuditProcessManagementTaskData,
    GetAuthorityAuditProcessManagementTaskData,
    GetCentralAuthorityAuditProcessManagementTaskData,
    GetHigherAuthorityAuditProcessManagementTaskData,
    LatestAuditProcessManagementStatus,
    OnsiteAuditScoreDict,
    ReControlAuditProcessManagementImprovementEntry,
    ScoreRecord,
    UpsertAuditProcessManagementTaskDataResponse,
    UserAgencyResponse,
)

logger = logging.getLogger(__name__)


async def get_prepare_creating_audit_process_management_task_service(
    audit_session_id: UUID,
    authority_id: UUID,
    audit_date: date,
    fill_date_from: date,
    fill_date_to: date,
) -> CreatingAuditProcessManagementTask:
    """建立管考作業時，先拉出相關資料準備要建立的資料結構"""
    # 從稽核場次和機關中取出新增管考作業需要的相關欄位
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/audit_process_management/gql/get_prepare_creating_audit_process_management_task.gql",
            {"id": str(audit_session_id), "authority_id": str(authority_id)},
        )

    audit_sessions = check_resp.get("audit_sessions")
    if not audit_sessions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="稽核場次不存在"
        )

    audit_session = audit_sessions[0]

    on_site_audit_date = date.fromisoformat(audit_session.get("on_site_audit_date"))
    year = on_site_audit_date.year
    authority = audit_session.get("authority")
    audit_category = ""
    if audit_session.get("audit_category"):
        audit_category = audit_session.get("audit_category").get("name") or ""
    audit_method = ""
    if audit_session.get("audit_method"):
        audit_method = audit_session.get("audit_method").get("name") or ""
    authority_name = ""
    highter_name = ""
    higher_oid = ""
    central_name = ""
    central_oid = ""
    authority_oid = ""
    security_level = ""
    property_name = ""
    authority_type_name = ""
    if authority:
        authority_name = authority.get("authority_name") or ""
        highter_name = authority.get("highter_name") or ""
        higher_oid = authority.get("higher_oid") or ""
        central_name = authority.get("central_name") or ""
        central_oid = authority.get("central_oid") or ""
        authority_oid = authority.get("authority_oid") or ""
        security_level = authority.get("security_level") or ""
        property_name = authority.get("property_name") or ""
        authority_type_name = authority.get("type_name") or ""
    return {
        "year": year,
        "audit_date": audit_date,
        "fill_date_from": fill_date_from,
        "fill_date_to": fill_date_to,
        "on_site_audit_date": on_site_audit_date,
        "authority_id": authority_id,
        "authority_name": authority_name,
        "highter_name": highter_name,
        "higher_oid": higher_oid,
        "central_name": central_name,
        "central_oid": central_oid,
        "audit_method": audit_method,
        "audit_session_id": audit_session_id,
        "authority_oid": authority_oid,
        "security_level": security_level,
        "audit_category": audit_category,
        "property_name": property_name,
        "authority_type_name": authority_type_name,
    }


async def create_audit_process_management_task_service(
    creating_audit_process_management_task: dict,
) -> AuditProcessManagementTask:
    """把 get_prepare_creating_audit_process_management_task_service準備的資料實際打下去新增管考
    新增管考作業
    參數為 get_prepare_creating_audit_process_management_task_service 的回傳值，在 router.py 中會先呼叫該函式取得相關欄位
    並將其傳入此函式進行新增管考作業的動作"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/create_audit_process_management_task.gql",
            {"object": creating_audit_process_management_task},
        )

    created_audit_process_management_task = resp.get(
        "insert_audit_process_management_task_one"
    )
    if not created_audit_process_management_task:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="新增管考作業失敗",
        )

    return created_audit_process_management_task


async def create_audit_process_management_status_service(
    creating_audit_process_management_status: dict,
) -> AuditProcessManagementStatus:
    """新增管考作業狀態，新增管考後需要一併新增管考作業狀態"""
    # 新增管考作業狀態
    # 需要帶 audit_session_id, audit_process_management_task_id 參數即可
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/create_audit_process_management_status.gql",
            {
                "object": creating_audit_process_management_status,
            },
        )
    # 取得新增的管考作業狀態
    created_audit_process_management_status = resp.get(
        "insert_audit_process_management_status_one"
    )
    if not created_audit_process_management_status:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="新增管考作業狀態失敗",
        )

    return created_audit_process_management_status


async def update_audit_process_management_task_by_id(
    id: UUID,
    updating_audit_process_management_task: dict,
) -> AuditProcessManagementTask:
    """更新管考作業的 audit_process_management_status_id，要把剛新增的 audit_process_management_status.id 更新過來"""
    # 更新管考作業的 audit_process_management_status_id
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/update_audit_process_management_task_by_id.gql",
            {
                "id": str(id),
                "set": updating_audit_process_management_task,
            },
        )

    updated_audit_process_management_task = resp.get(
        "update_audit_process_management_task_by_pk"
    )
    if not updated_audit_process_management_task:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新管考作業狀態失敗",
        )

    return updated_audit_process_management_task


async def get_audit_session_id_by_audit_process_management_task_id(
    audit_process_management_task_id: UUID,
) -> UUID:
    """
    透過 audit_process_management_task_id 取得 audit_session_id
    """
    async with get_gql_client() as c:
        get_audit_session_id_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session_id_by_audit_process_management_task_id.gql",
            {"id": str(audit_process_management_task_id)},
        )
    return get_audit_session_id_resp.get("audit_process_management_task", {})[0].get(
        "audit_session_id"
    )


async def get_authority_id_by_audit_process_management_task_id(
    audit_process_management_task_id: UUID,
) -> UUID:
    """
    透過 audit_process_management_task_id 取得 authority_id
    """
    async with get_gql_client() as c:
        get_authority_id_resp = await c.execute(
            "app/audit_process_management/gql/get_authority_id_by_audit_process_management_task_id.gql",
            {"id": str(audit_process_management_task_id)},
        )
    return get_authority_id_resp.get("audit_process_management_task", {})[0].get(
        "authority_id"
    )


async def get_audit_process_management_statuses_by_audit_process_management_task_id(
    audit_process_management_task_id: UUID,
) -> list[AuditProcessManagementStatus]:
    """透過 audit_process_management_task_id 取得管考歷程"""
    async with get_gql_client() as c:
        audit_process_management_status_list_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_statuses_by_task_id.gql",
            {
                "task_id": str(audit_process_management_task_id),
                "order_by": {"created_at": "desc"},
            },
        )
    return audit_process_management_status_list_resp.get(
        "audit_process_management_status"
    )


async def compose_audit_report_generator_record(audit_report_generator) -> dict:
    """整理審核項目的 分類、項目、發生原因、因應作為辦理情形"""
    improvement_entries = audit_report_generator.get(
        "audit_process_management_improvement_entries"
    )

    if audit_report_generator.get("audit_form_type") == AuditFormType.onsite_audit:
        document_entry_type = "onsite_audit_score_sheet"
    else:
        document_entry_type = "technical_inspection_report"
    result = {
        "document_entry_id": audit_report_generator.get("id"),
        "document_entry_type": document_entry_type,
        "category": audit_report_generator.get("audit_form_category"),
        "item": audit_report_generator.get("final_content"),
        "reason": "",
        "description": "",
    }

    if improvement_entries:
        improvement_entry = improvement_entries[0]

        result["reason"] = improvement_entry.get("audit_improve_reason", "")
        result["description"] = improvement_entry.get("audit_execution_description", "")

    return result


async def filter_reviewed_and_not_reviewed_audit_process_management_improvement_entries(
    review_entries: list,
) -> dict:
    """整理管考作業 和 主管機關審核是否為已審核 或 未審核"""
    result = {}
    is_agreed = True

    if not review_entries:
        is_agreed = False

    for review_entry in review_entries:
        id = review_entry.get("id")
        review_status = review_entry.get("review_status")
        reviewer_type = review_entry.get("reviewer_type")
        review_note = review_entry.get("review_note")

        if review_status is not True:
            is_agreed = False

        if reviewer_type == ReviewType.higher_authority:
            result["higher_review_id"] = id
            result["higher_review_status"] = review_status
            result["higher_review_note"] = review_note
        else:
            result["central_review_id"] = id
            result["central_review_status"] = review_status
            result["central_review_note"] = review_note

    return {"result": result, "is_agreed": is_agreed}


async def get_audit_report_generator_by_audit_session_id_audit_form_type(
    audit_session_id: UUID,
    audit_form_type: str,
) -> AuditReportGeneratorItem:
    async with get_gql_client() as c:
        audit_report_generators_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_report_generator_by_audit_session_id_audit_form_type_content_category.gql",
            {
                "audit_session_id": str(audit_session_id),
                "audit_form_type": audit_form_type,
                "content_category": False,
            },
        )

    audit_report_generators = audit_report_generators_resp.get("audit_report_generator")

    reviewed_list = []
    not_reviewed_list = []

    for audit_report_generator in audit_report_generators:
        # 整理審核事項的 分類、項目、發生原因、因應作為辦理情形
        result = await compose_audit_report_generator_record(audit_report_generator)

        # 整理已審核和未審核的項目
        # 每一個審核項目，只會有一筆 audit_process_management_improvement_entry，所以 array只會有一筆資料

        improvement_entries = audit_report_generator.get(
            "audit_process_management_improvement_entries"
        )

        if not improvement_entries:
            not_reviewed_list.append(result)

        audit_process_management_status = None

        for improvement_entry in improvement_entries:
            result["id"] = improvement_entry.get(
                "id"
            )  # 改善事項的id audit_process_management_improvement_entry.id
            result["audit_improve_schedule_date"] = improvement_entry.get(
                "audit_improve_schedule_date"
            )  # 時程規劃日期
            result["self_evaluation"] = improvement_entry.get("self_evaluation")  # 自評
            result["audit_proof_material"] = improvement_entry.get(
                "audit_proof_material"
            )  # 佐證資料

            # 取出管考狀態的主管機關送審時間
            if not audit_process_management_status:
                audit_process_management_status_id = improvement_entry.get(
                    "audit_process_management_status_id"
                )
                audit_process_management_status = (
                    await get_audit_process_management_status_by_id(
                        id=audit_process_management_status_id
                    )
                )

            audited_competent_authority_submit_date = (
                audit_process_management_status.get(
                    "audited_competent_authority_submit_date"
                )
            )
            review_entries = improvement_entry.get(
                "audit_process_management_improvement_entry_reviews"
            )

            if not review_entries:  # 尚未填寫 -> 尚未審核
                result["higher_review_status"] = "-"  # 上級機關
                result["higher_review_note"] = "-"  # 上級機關備註
                result["central_review_status"] = "-"  # 主管機關
                result["central_review_note"] = "-"  # 主管機關備註

                not_reviewed_list.append(result)
            else:
                filtered_result = await filter_reviewed_and_not_reviewed_audit_process_management_improvement_entries(
                    review_entries
                )
                result |= filtered_result.get("result")

                # 都同意、主管機關也同意、主管機關送審時間不等於 None歸類在 同意項目
                if (
                    filtered_result.get("is_agreed")
                    and filtered_result.get("result").get("central_review_status")
                    and audited_competent_authority_submit_date
                ):
                    reviewed_list.append(result)
                else:
                    not_reviewed_list.append(result)

    return {"reviewed_list": reviewed_list, "not_reviewed_list": not_reviewed_list}


async def get_authority_audit_report_generator_by_audit_session_id_audit_form_type(
    audit_session_id: UUID,
    audit_form_type: str,
) -> AuditReportGeneratorItem:
    async with get_gql_client() as c:
        audit_report_generators_resp = await c.execute(
            "app/audit_process_management/gql/get_authority_audit_report_generator_by_audit_session_id_audit_form_type_content_category.gql",
            {
                "audit_session_id": str(audit_session_id),
                "audit_form_type": audit_form_type,
                "content_category": False,
            },
        )

    audit_report_generators = audit_report_generators_resp.get("audit_report_generator")

    reviewed_list = []
    not_reviewed_list = []

    for audit_report_generator in audit_report_generators:
        # 整理審核事項的 分類、項目、發生原因、因應作為辦理情形
        result = await compose_audit_report_generator_record(audit_report_generator)

        # 整理已審核和未審核的項目
        # 每一個審核項目，只會有一筆 audit_process_management_improvement_entry，所以 array只會有一筆資料

        improvement_entries = audit_report_generator.get(
            "audit_process_management_improvement_entries"
        )

        if not improvement_entries:
            not_reviewed_list.append(result)

        for improvement_entry in improvement_entries:
            result["id"] = improvement_entry.get(
                "id"
            )  # 改善事項的id audit_process_management_improvement_entry.id
            result["audit_improve_schedule_date"] = improvement_entry.get(
                "audit_improve_schedule_date"
            )  # 時程規劃日期
            result["self_evaluation"] = improvement_entry.get("self_evaluation")  # 自評
            result["audit_proof_material"] = improvement_entry.get(
                "audit_proof_material"
            )  # 佐證資料

            review_entries = improvement_entry.get(
                "audit_process_management_improvement_entry_reviews"
            )

            filtered_result = await filter_reviewed_and_not_reviewed_audit_process_management_improvement_entries(
                review_entries
            )

            if filtered_result.get("is_agreed"):
                reviewed_list.append(result)
            else:
                not_reviewed_list.append(result)

    return {"reviewed_list": reviewed_list, "not_reviewed_list": not_reviewed_list}


async def get_onsite_audit_score_by_audit_session_id(
    audit_session_id: UUID,
) -> OnsiteAuditScoreDict:
    async with get_gql_client() as c:
        onsite_audit_score_list_resp = await c.execute(
            "app/audit_process_management/gql/get_onsite_audit_score_by_audit_session_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "order_by": {"created_at": "desc"},
            },
        )
    onstie_audit_scores = onsite_audit_score_list_resp.get("onsite_audit_score_entry")

    ot_list = []
    it_list = []

    for entry in onstie_audit_scores:
        item = entry["onsite_audit_score_item"]
        phrase_name = item["phrase"]["name"]
        score_info = {
            "id": entry["id"],
            "category": phrase_name,
            "item": item["content"],
            "max_score": item["max_score"],
            "score": entry["score"],
        }
        if phrase_name == "工業控制":
            ot_list.append(score_info)
        else:
            it_list.append(score_info)

    return {
        "ot_onsite_audit_scores": ot_list,
        "it_onsite_audit_scores": it_list,
    }


async def get_technical_audit_score_by_audit_session_id(
    audit_session_id,
) -> list[ScoreRecord]:
    async with get_gql_client() as c:
        technical_inspection_audit_score_list_resp = await c.execute(
            "app/audit_process_management/gql/get_technical_audit_score_by_audit_session_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "order_by": [{"technical_inspection_item": {"category_id": "asc"}}],
            },
        )
    technical_inspection_audit_scores = technical_inspection_audit_score_list_resp.get(
        "technical_inspection_item_score"
    )

    results = []
    for entry in technical_inspection_audit_scores:
        item = entry["technical_inspection_item"]
        category = item["technical_inspection_category"]

        results.append(
            {
                "id": entry["id"],
                "category": category["name"],
                "item": item["name"],
                "max_score": float(category["allocation"]),
                "score": entry["score"],
            }
        )
    return results


async def get_competent_review_status(audit_session_id: UUID) -> dict:
    """取得主管機關是否結案和審核狀態"""
    async with get_gql_client() as c:
        audit_report_generator_resp = await c.execute(
            "app/audit_process_management/gql/get_competent_review_status.gql",
            {
                "audit_session_id": str(audit_session_id),
                "content_category": False,
            },
        )

    audit_report_generators = audit_report_generator_resp.get("audit_report_generator")

    audited_competent_review_conclusion = True  # 主管機關審核結果
    is_audited_competent_closed = True  # 主管機關審核是否結案
    is_all_self_evaluation_equals_one = True  # 自評是否皆為完成

    for item in audit_report_generators:
        audit_process_management_improvement_entries = item.get(
            "audit_process_management_improvement_entries"
        )

        if not audit_process_management_improvement_entries:
            return {
                "audited_competent_review_conclusion": False,
                "is_audited_competent_closed": False,
            }

        for improvement_entry in audit_process_management_improvement_entries:
            self_evaluation = improvement_entry.get("self_evaluation")
            review_entries = improvement_entry.get(
                "audit_process_management_improvement_entry_reviews"
            )

            if self_evaluation != 1:
                is_all_self_evaluation_equals_one = False

            if not review_entries or len(review_entries) == 1:
                return {
                    "audited_competent_review_conclusion": False,
                    "is_audited_competent_closed": False,
                }

            for review_entry in review_entries:
                review_status = review_entry.get("review_status")
                reviewer_type = review_entry.get("reviewer_type")
                if reviewer_type == ReviewType.competent_authority:
                    is_audited_competent_closed = (
                        is_audited_competent_closed and review_status
                    )
                    audited_competent_review_conclusion = (
                        audited_competent_review_conclusion and review_status
                    )
    return {
        "audited_competent_review_conclusion": audited_competent_review_conclusion,
        "is_audited_competent_closed": is_audited_competent_closed
        and is_all_self_evaluation_equals_one,
    }


async def get_audit_process_management_task_data_by_id(
    id: UUID,
) -> AuditControlTaskInfo:
    async with get_gql_client() as c:
        audit_process_management_task_list_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_data_by_id.gql",
            {"id": str(id)},
        )

    audit_process_management_task = audit_process_management_task_list_resp.get(
        "audit_process_management_task"
    )[0]

    async with get_gql_client() as c:
        audit_process_management_status_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_status_info_by_id.gql",
            {
                "id": str(
                    audit_process_management_task.get(
                        "audit_process_management_status_id"
                    )
                )
            },
        )

    status = audit_process_management_status_resp.get(
        "audit_process_management_status_by_pk"
    )

    audited_competent_review_conclusion = await get_competent_review_status(
        audit_session_id=audit_process_management_task.get("audit_session_id")
    )

    return {
        "id": id,  # 管考作業id
        "audit_process_management_status_id": audit_process_management_task.get(
            "audit_process_management_status_id"
        ),  # 管考狀態 id
        "authority_name": audit_process_management_task.get(
            "authority_name"
        ),  # 機關名稱
        "authority_id": audit_process_management_task.get("authority_id"),  # 機關 id
        "on_site_audit_date": audit_process_management_task.get(
            "on_site_audit_date"
        ),  # 稽核日期
        "audit_category": audit_process_management_task.get(
            "audit_category"
        ),  # 稽核類型
        "audit_method": audit_process_management_task.get("audit_method"),  # 稽核方式
        "authority_oid": audit_process_management_task.get(
            "authority_oid"
        ),  # 機關名稱 oid
        "security_level": audit_process_management_task.get(
            "security_level"
        ),  # 資通安全責任等級
        "property_name": audit_process_management_task.get("property_name"),  # 屬性
        "authority_type_name": audit_process_management_task.get(
            "authority_type_name"
        ),  # 機關屬性(資安法) - 主選項 (公務機關/特定非公務機關) -> authority.type_name
        "highter_name": audit_process_management_task.get(
            "highter_name"
        ),  # 上一級機關名稱
        "higher_oid": audit_process_management_task.get("higher_oid"),  # 上一級機關 oid
        "audit_date": audit_process_management_task.get("audit_date"),  # 管考日期
        "fill_date_from": audit_process_management_task.get(
            "fill_date_from"
        ),  # 填寫日期起
        "fill_date_to": audit_process_management_task.get("fill_date_to"),  # 填寫日期迄
        "authority_note": audit_process_management_task.get(
            "authority_note"
        ),  # 對機關註解
        "audit_process_management_status": {
            "id": status.get("id"),  # 管考作業狀態id
            "admin_submit_date": status.get("admin_submit_date"),  # 管理員送出日期
            "audited_agency_submit_date": status.get(
                "audited_agency_submit_date"
            ),  # 受稽機關送出日期
            "audited_superior_agency_submit_date": status.get(
                "audited_superior_agency_submit_date"
            ),  # 受稽上級機關送出日期
            "audited_competent_authority_submit_date": status.get(
                "audited_competent_authority_submit_date"
            ),  # 受稽主管機關送出日期
            "audited_competent_authority_review_status": status.get(
                "audited_competent_authority_review_status"
            ),  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            "audited_process_status": status.get(
                "audited_process_status"
            ),  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成
            "updated_at": status.get("updated_at"),  # 最後更新時間
            "is_audited_competent_closed": audited_competent_review_conclusion.get(
                "is_audited_competent_closed"
            ),  # 主管機關結案
            "audited_competent_review_conclusion": audited_competent_review_conclusion.get(
                "audited_competent_review_conclusion"
            ),  # 主管機關審核結果 0: 不同意 1:同意
        },
    }


async def get_not_admin_audit_process_management_task_data_by_id(
    id: UUID,
) -> AuditControlTaskInfo:
    async with get_gql_client() as c:
        audit_process_management_task_list_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_data_by_id.gql",
            {"id": str(id)},
        )

    audit_process_management_task = audit_process_management_task_list_resp.get(
        "audit_process_management_task"
    )[0]

    return {
        "id": id,  # 管考作業id
        "audit_process_management_status_id": audit_process_management_task.get(
            "audit_process_management_status_id"
        ),  # 管考狀態 id
        "on_site_audit_date": audit_process_management_task.get(
            "on_site_audit_date"
        ),  # 稽核日期
        "authority_id": audit_process_management_task.get("authority_id"),  # 機關 id
        "audit_date": audit_process_management_task.get("audit_date"),  # 管考日期
        "fill_date_from": audit_process_management_task.get(
            "fill_date_from"
        ),  # 填寫日期起
        "fill_date_to": audit_process_management_task.get("fill_date_to"),  # 填寫日期迄
        "authority_note": audit_process_management_task.get(
            "authority_note"
        ),  # 對機關註解
    }


async def get_audit_process_management_task_agencies_by_task_id_is_user_id_null(
    audit_process_management_task_id: UUID,
    is_user_null: bool,
) -> list[Agency]:
    async with get_gql_client() as c:
        audit_process_management_status_list_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_agencies_by_task_id_is_user_id_null.gql",
            {"task_id": audit_process_management_task_id, "is_user_null": is_user_null},
        )
    return audit_process_management_status_list_resp.get(
        "audit_process_management_task_agencies"
    )


async def get_compliance_stauts_by_audit_session_id(audit_session_id: UUID) -> dict:
    """取得法尊情形"""
    async with get_gql_client() as c:
        audit_report_generator_resp = await c.execute(
            "app/audit_process_management/gql/get_compliance_status_by_audit_session_id.gql",
            {
                "audit_session_id": str(audit_session_id),
                "content_category": True,
            },
        )

    audit_report_generators = audit_report_generator_resp.get("audit_report_generator")

    technical_inspection_compliance_statuses = []
    onsite_audit_compliance_statuses = []

    for report_generator in audit_report_generators:
        data = {
            "item": report_generator.get("final_content"),
            "category": report_generator.get("audit_form_category"),
        }
        if (
            report_generator.get("audit_form_type")
            == AuditFormType.technical_inspection
        ):
            technical_inspection_compliance_statuses.append(data)
        else:
            onsite_audit_compliance_statuses.append(data)

    return {
        "technical_inspection_compliance_statuses": technical_inspection_compliance_statuses,
        "onsite_audit_compliance_statuses": onsite_audit_compliance_statuses,
    }


async def get_users_by_task_id(task_id: UUID) -> UserAgencyResponse:
    """取得聯絡人下拉式選單"""
    authority_id = await get_authority_id_by_audit_process_management_task_id(
        audit_process_management_task_id=task_id
    )

    authority = await get_authority_by_id(authority_id)

    highter_name = authority.get("highter_name")
    central_name = authority.get("central_name")
    authority_type = authority.get("authority_type")
    higher_users = []

    if authority_type == "公務機關":  # type_name 公務機關 -> 鎖定 上級機關
        higher_authority = await get_authority_by_authority_name(highter_name)
        if higher_authority:
            higher_users = await get_users_by_authority_id(higher_authority.get("id"))
    else:  # type_name 特定非公務機關 -> 鎖定 中央機關
        central_authority = await get_authority_by_authority_name(central_name)
        if central_authority:
            higher_users = await get_users_by_authority_id(central_authority.get("id"))

    admin_authority = await get_authority_by_authority_name("數位發展部資通安全署")
    central_users = await get_users_by_authority_id(admin_authority.get("id"))

    authority_users = await get_users_by_authority_id(authority_id)

    return {
        "authority": authority_users,
        "higher_authority": higher_users,
        "central_authority": central_users,
    }


async def get_control_task_admin_view_service(
    audit_process_management_task_id: UUID,
) -> GetAuditProcessManagementTaskData:
    """
    取得管考作業>填寫頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id (UUID): 管考作業 ID。
        user_role (str): 管考角色(ex. 管理員、機關、主管機關、上級機關)用來判斷需要回傳哪些資訊
    回傳:
       dict: 包含管考作業 ID、受稽機關場次填寫的稽核發現資料、受稽機關場次填寫的技術檢測資料，以及受稽機關場次填寫的實地稽核評分。
    """
    resp_data = {"audit_process_management_task_id": audit_process_management_task_id}

    # 1. 利用`audit_process_management_task_id`查詢audit_session_id
    audit_session_id = await get_audit_session_id_by_audit_process_management_task_id(
        audit_process_management_task_id
    )

    # 2. 利用`audit_process_management_task_id查詢管考歷程`查詢受稽機關場管考歷程
    resp_data["audit_process_management_status_entries"] = (
        await get_audit_process_management_statuses_by_audit_process_management_task_id(
            audit_process_management_task_id
        )
    )

    # 3. 利用`audit_session_id` and audit_form_type=onsite_audit查詢受稽機關場次填寫的稽核發現 onsite_audit
    # 3. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    # 3. content_category 是 false的 filter 表是撈出待改善
    resp_data["audit_report_generator_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="onsite_audit"
        )
    )

    # 4. 利用`audit_session_id` and audit_form_type=technical_inspection查詢受稽機關場次填寫的技術檢測發現
    # 4. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    resp_data["technical_inspection_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="technical_inspection"
        )
    )
    # 5. 利用`audit_session_id`查詢受稽機關場次填寫的實地稽核評分
    resp_data["onsite_audit_score_entry"] = (
        await get_onsite_audit_score_by_audit_session_id(audit_session_id)
    )

    # 6. 利用`audit_session_id`查詢受稽機關場次填寫的技術檢測評分 (table technical_inspection_category, technical_inspection_item, technical_inspection_item_score)
    resp_data["technical_inspection_audit_score_entries"] = (
        await get_technical_audit_score_by_audit_session_id(audit_session_id)
    )

    # 7. 從 audit_process_management_task 取出基本資訊
    resp_data["audit_process_management_task"] = (
        await get_audit_process_management_task_data_by_id(
            str(audit_process_management_task_id)
        )
    )

    # 8. 取出聯絡人資訊 by task_id
    resp_data["audit_process_management_task_agencies"] = (
        await get_audit_process_management_task_agencies_by_task_id_is_user_id_null(
            audit_process_management_task_id=str(audit_process_management_task_id),
            is_user_null=True,
        )
    )

    # 9. 取出機關聯絡人 by audit_process_management_task_id, is_user_null=False
    resp_data["user_agencies"] = (
        await get_audit_process_management_task_agencies_by_task_id_is_user_id_null(
            audit_process_management_task_id=str(audit_process_management_task_id),
            is_user_null=False,
        )
    )
    # 9.1 取得機關聯絡人下拉式選單 by audit_process_management_task_id
    resp_data["user_agencies_dropdown"] = await get_users_by_task_id(
        task_id=str(audit_process_management_task_id)
    )

    # 10. 實地稽核法遵符合情形
    # 11. 技術檢測法遵符合情形
    compliance_status = await get_compliance_stauts_by_audit_session_id(
        audit_session_id=audit_session_id
    )
    resp_data["technical_inspection_compliance_statuses"] = compliance_status.get(
        "technical_inspection_compliance_statuses"
    )
    resp_data["onsite_audit_compliance_statuses"] = compliance_status.get(
        "onsite_audit_compliance_statuses"
    )

    return GetAuditProcessManagementTaskData(**resp_data)


async def get_control_task_authority_view_service(
    audit_process_management_task_id: UUID,
) -> GetAuthorityAuditProcessManagementTaskData:
    """
    取得稽核管考 > 機關填寫 > 填寫頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id (UUID): 管考作業 ID。
        user_role (str): 管考角色(ex. 管理員、機關、主管機關、上級機關)用來判斷需要回傳哪些資訊
    回傳:
       dict: 包含管考作業 ID、受稽機關場次填寫的稽核發現資料、受稽機關場次填寫的技術檢測資料，以及受稽機關場次填寫的實地稽核評分。
    """
    resp_data = {"audit_process_management_task_id": audit_process_management_task_id}

    # 1. 利用`audit_process_management_task_id`查詢audit_session_id
    audit_session_id = await get_audit_session_id_by_audit_process_management_task_id(
        audit_process_management_task_id
    )

    # 2. 利用`audit_process_management_task_id查詢管考歷程`查詢受稽機關場管考歷程
    resp_data["audit_process_management_status_entries"] = (
        await get_audit_process_management_statuses_by_audit_process_management_task_id(
            audit_process_management_task_id
        )
    )

    # 3. 利用`audit_session_id` and audit_form_type=onsite_audit查詢受稽機關場次填寫的稽核發現 onsite_audit
    # 3. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    # 3. content_category 是 false的 filter 表是撈出待改善
    resp_data["audit_report_generator_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="onsite_audit"
        )
    )

    # 4. 利用`audit_session_id` and audit_form_type=technical_inspection查詢受稽機關場次填寫的技術檢測發現
    # 4. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    resp_data["technical_inspection_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="technical_inspection"
        )
    )

    # 5. 從 audit_process_management_task 取出基本資訊
    resp_data["audit_process_management_task"] = (
        await get_audit_process_management_task_data_by_id(
            str(audit_process_management_task_id)
        )
    )
    # 6. 實地稽核法遵符合情形
    # 7. 技術檢測法遵符合情形
    compliance_status = await get_compliance_stauts_by_audit_session_id(
        audit_session_id=audit_session_id
    )
    resp_data["technical_inspection_compliance_statuses"] = compliance_status.get(
        "technical_inspection_compliance_statuses"
    )
    resp_data["onsite_audit_compliance_statuses"] = compliance_status.get(
        "onsite_audit_compliance_statuses"
    )

    return GetAuthorityAuditProcessManagementTaskData(**resp_data)


async def get_control_task_higher_review_service(
    audit_process_management_task_id: UUID,
) -> GetHigherAuthorityAuditProcessManagementTaskData:
    """
    取得稽核管考 > 上級機關 > 審核頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id (UUID): 管考作業 ID。
    回傳:
       dict: 包含管考作業 ID、受稽機關場次填寫的稽核發現資料、受稽機關場次填寫的技術檢測資料，以及受稽機關場次填寫的實地稽核評分。
    """
    resp_data = {"audit_process_management_task_id": audit_process_management_task_id}

    # 1. 利用`audit_process_management_task_id`查詢audit_session_id
    audit_session_id = await get_audit_session_id_by_audit_process_management_task_id(
        audit_process_management_task_id
    )

    # 2. 利用`audit_process_management_task_id查詢管考歷程`查詢受稽機關場管考歷程
    resp_data["audit_process_management_status_entries"] = (
        await get_audit_process_management_statuses_by_audit_process_management_task_id(
            audit_process_management_task_id
        )
    )

    # 3. 利用`audit_session_id` and audit_form_type=onsite_audit查詢受稽機關場次填寫的稽核發現 onsite_audit
    # 3. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    # 3. content_category 是 false的 filter 表是撈出待改善
    resp_data["audit_report_generator_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="onsite_audit"
        )
    )

    # 4. 利用`audit_session_id` and audit_form_type=technical_inspection查詢受稽機關場次填寫的技術檢測發現
    # 4. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    resp_data["technical_inspection_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="technical_inspection"
        )
    )

    # 5. 從 audit_process_management_task 取出基本資訊
    resp_data["audit_process_management_task"] = (
        await get_audit_process_management_task_data_by_id(
            str(audit_process_management_task_id)
        )
    )

    # 6. 實地稽核法遵符合情形
    # 7. 技術檢測法遵符合情形
    compliance_status = await get_compliance_stauts_by_audit_session_id(
        audit_session_id=audit_session_id
    )
    resp_data["technical_inspection_compliance_statuses"] = compliance_status.get(
        "technical_inspection_compliance_statuses"
    )
    resp_data["onsite_audit_compliance_statuses"] = compliance_status.get(
        "onsite_audit_compliance_statuses"
    )

    return GetHigherAuthorityAuditProcessManagementTaskData(**resp_data)


async def get_control_task_central_review_service(
    audit_process_management_task_id: UUID,
) -> GetCentralAuthorityAuditProcessManagementTaskData:
    """
    取得稽核管考 > 主管機關審核 > 審核頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id (UUID): 管考作業 ID。
        user_role (str): 管考角色(ex. 管理員、機關、主管機關、上級機關)用來判斷需要回傳哪些資訊
    回傳:
       dict: 包含管考作業 ID、受稽機關場次填寫的稽核發現資料、受稽機關場次填寫的技術檢測資料，以及受稽機關場次填寫的實地稽核評分。
    """
    resp_data = {"audit_process_management_task_id": audit_process_management_task_id}

    # 1. 利用`audit_process_management_task_id`查詢audit_session_id
    audit_session_id = await get_audit_session_id_by_audit_process_management_task_id(
        audit_process_management_task_id
    )

    # 2. 利用`audit_process_management_task_id查詢管考歷程`查詢受稽機關場管考歷程
    resp_data["audit_process_management_status_entries"] = (
        await get_audit_process_management_statuses_by_audit_process_management_task_id(
            audit_process_management_task_id
        )
    )

    # 3. 利用`audit_session_id` and audit_form_type=onsite_audit查詢受稽機關場次填寫的稽核發現 onsite_audit
    # 3. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    # 3. content_category 是 false的 filter 表是撈出待改善
    resp_data["audit_report_generator_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="onsite_audit"
        )
    )

    # 4. 利用`audit_session_id` and audit_form_type=technical_inspection查詢受稽機關場次填寫的技術檢測發現
    # 4. 裡面的欄位 audit_process_management_improvement_entries陣列只有一筆最新的資料
    resp_data["technical_inspection_entry"] = (
        await get_audit_report_generator_by_audit_session_id_audit_form_type(
            audit_session_id=audit_session_id, audit_form_type="technical_inspection"
        )
    )

    # 5. 從 audit_process_management_task 取出基本資訊
    resp_data["audit_process_management_task"] = (
        await get_audit_process_management_task_data_by_id(
            str(audit_process_management_task_id)
        )
    )

    # 6. 實地稽核法遵符合情形
    # 7. 技術檢測法遵符合情形
    compliance_status = await get_compliance_stauts_by_audit_session_id(
        audit_session_id=audit_session_id
    )
    resp_data["technical_inspection_compliance_statuses"] = compliance_status.get(
        "technical_inspection_compliance_statuses"
    )
    resp_data["onsite_audit_compliance_statuses"] = compliance_status.get(
        "onsite_audit_compliance_statuses"
    )

    return GetCentralAuthorityAuditProcessManagementTaskData(**resp_data)


async def update_audit_process_management_status_by_id(
    id: UUID, updating_audit_process_management_status: dict
) -> dict:
    """更新管考狀態"""
    async with get_gql_client() as c:
        audit_process_management_task_status_resp = await c.execute(
            "app/audit_process_management/gql/update_audit_process_management_status_by_id.gql",
            {
                "id": str(id),
                "set": updating_audit_process_management_status,
            },
        )

    return audit_process_management_task_status_resp.get(
        "update_audit_process_management_status_by_pk"
    )


async def upsert_audit_process_management_improvement_entries_service(
    audit_process_management_task_id: UUID,
    is_completed: bool,
    authority_note: str,
    audit_process_management_task_agencies: list,
) -> UpsertAuditProcessManagementTaskDataResponse:
    """
    更新管考作業>填寫頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id(UUID): 管考作業 ID。
        is_completed(Boolean):是否送出。
        authority_note(String):對機關註解。
        audit_process_management_task_agencies(List): 機關聯絡人。
    回傳:
       dict: 包含管考作業 ID、更新對機關註解、待改善事項、機關審核事項，以及機關聯絡人是否成功。
    """
    resp_data = {
        "audit_process_management_task_id": audit_process_management_task_id,
        "audit_process_management_status": False,
        "is_completed": is_completed,
    }
    # 0. 先用 task_id 去撈對應的 status
    async with get_gql_client() as c:
        audit_process_management_task_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_by_id.gql",
            {"id": str(audit_process_management_task_id)},
        )
    audit_process_management_task_data = audit_process_management_task_resp.get(
        "audit_process_management_task"
    )[0]
    audit_process_management_status_id = audit_process_management_task_data.get(
        "audit_process_management_status_id"
    )
    async with get_gql_client() as c:
        audit_process_management_status_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_status_by_id.gql",
            {"id": str(audit_process_management_status_id)},
        )
    audit_process_management_status_data = audit_process_management_status_resp.get(
        "audit_process_management_status_by_pk"
    )

    if audit_process_management_status_data.get("admin_submit_date"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="管考作業狀態為已送出，禁止更新",
        )

    # 1.如果前端有送audit_process_management_task_agencies，則更新機關聯絡人。
    if audit_process_management_task_agencies:
        async with get_gql_client() as c:
            audit_process_management_task_agencies_list_resp = await c.execute(
                "app/audit_process_management/gql/upsert_audit_process_management_task_agencies.gql",
                {"objects": audit_process_management_task_agencies},
            )
        resp_data["audit_process_management_task_agencies"] = (
            audit_process_management_task_agencies_list_resp is not None
            and "insert_audit_process_management_task_agencies"
            in audit_process_management_task_agencies_list_resp
            and audit_process_management_task_agencies_list_resp[
                "insert_audit_process_management_task_agencies"
            ]["affected_rows"]
            > 0
        )
    # 2.如果前端有送authority_note，則更新對機關註解
    if authority_note:
        updated_audit_process_management_task = (
            await update_audit_process_management_task_by_id(
                id=audit_process_management_task_id,
                updating_audit_process_management_task={
                    "authority_note": authority_note
                },
            )
        )
        resp_data["audit_process_management_task"] = (
            updated_audit_process_management_task is not None
            and "id" in updated_audit_process_management_task
        )

    if is_completed:
        updated_status = await update_audit_process_management_status_by_id(
            audit_process_management_status_id, {"admin_submit_date": "now()"}
        )
        resp_data["audit_process_management_status"] = (
            updated_status is not None and "id" in updated_status
        )

    return resp_data


async def upsert_authority_audit_process_management_improvement_entries_service(
    audit_process_management_task_id: UUID,
    is_completed: bool,
    audit_process_management_improvement_entries: list,
) -> UpsertAuditProcessManagementTaskDataResponse:
    """
    更新稽核管考 > 機關填寫 > 填寫頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id(UUID): 管考作業 ID。
        is_completed(Boolean):是否送出。
        authority_note(String):對機關註解。
        audit_process_management_improvement_entries(List): 待改善事項。
        audit_process_management_improvement_entry_review(List): 機關審核事項。
        audit_process_management_task_agencies(List): 機關聯絡人。
    回傳:
       dict: 包含管考作業 ID、更新對機關註解、待改善事項、機關審核事項，以及機關聯絡人是否成功。
    """
    resp_data = {
        "audit_process_management_task_id": audit_process_management_task_id,
        "audit_process_management_status": False,
    }
    # 0. 先用 task_id 去撈對應的 status
    async with get_gql_client() as c:
        audit_process_management_task_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_by_id.gql",
            {"id": str(audit_process_management_task_id)},
        )
    audit_process_management_task_data = audit_process_management_task_resp.get(
        "audit_process_management_task"
    )[0]
    audit_process_management_status_id = audit_process_management_task_data.get(
        "audit_process_management_status_id"
    )
    async with get_gql_client() as c:
        audit_process_management_status_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_status_by_id.gql",
            {"id": str(audit_process_management_status_id)},
        )
    audit_process_management_status_data = audit_process_management_status_resp.get(
        "audit_process_management_status_by_pk"
    )

    # 如果機關填寫時發現已送出受管考機關已送出填寫，會直接回傳錯誤訊息
    if audit_process_management_status_data.get("audited_agency_submit_date"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="受管考機關已完成填寫，禁止重複送出",
        )

    # 如果管理員尚未填寫，受管考機關禁止填寫
    if audit_process_management_status_data.get("admin_submit_date") is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="管理員尚未填寫，受管考機關暫時無法填寫",
        )
    # 1.如果前端有送audit_process_management_improvement_entries，則更新待改善事項 -> 機關填寫
    if audit_process_management_improvement_entries:
        async with get_gql_client() as c:
            audit_process_management_improvement_list_resp = await c.execute(
                "app/audit_process_management/gql/update_audit_process_management_improvement_entries.gql",
                {"objects": audit_process_management_improvement_entries},
            )
        resp_data["audit_process_management_improvement_entries"] = (
            audit_process_management_improvement_list_resp is not None
            and "insert_audit_process_management_improvement_entry"
            in audit_process_management_improvement_list_resp
            and audit_process_management_improvement_list_resp[
                "insert_audit_process_management_improvement_entry"
            ]["affected_rows"]
            > 0
        )
        num_of_not_filled = 0  # 尚未填寫的數量
        num_of_keep_trace = 0  # 需要持續追蹤的數量
        num_of_filled = 0  # 已完成
        for item in audit_process_management_improvement_entries:
            self_evaluation = item.get("self_evaluation")
            if self_evaluation == 2:
                num_of_keep_trace += 1
            elif self_evaluation == 1:
                num_of_filled += 1
            else:
                num_of_not_filled += 1

        update_audit_process_management_task_data = {
            "num_of_not_filled": num_of_not_filled,
            "num_of_filled": num_of_filled,
            "num_of_keep_trace": num_of_keep_trace,
        }
        updated_audit_process_management_task = await update_audit_process_management_task_by_id(
            id=audit_process_management_task_id,
            updating_audit_process_management_task=update_audit_process_management_task_data,
        )
        resp_data["audit_process_management_task"] = (
            updated_audit_process_management_task is not None
            and "id" in updated_audit_process_management_task
        )
    if is_completed:
        # 利用audit_process_management_task_id獲取audit_process_management_status_id
        audit_session_id = audit_process_management_task_data.get("audit_session_id")

        # 如果機關填寫送出填寫完成，更新管考狀態，
        # 受稽機關送出日期(audited_agency_submit_date)填 now()、
        # 管考狀態(audited_process_status)填  1-上級機關審核中、
        # 受稽上級機關審核狀態 (audited_superior_agency_review_status) 填 1-填寫中
        updated_status = await update_audit_process_management_status_by_id(
            audit_process_management_status_id,
            {
                "audited_agency_submit_date": "now()",
                "audited_process_status": 1,  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成 4-上級幾管審核退回 5-主管機關審核退回
                "audited_superior_agency_review_status": 1,  # 受稽上級機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            },
        )

        # 新增稽核管考審查稽催信 job
        await create_audit_control_review_reminder_mail_schedule_job(
            resource_id=audit_process_management_task_id,
            payload={},
            calculate_date=updated_status.get("audited_agency_submit_date"),
        )

        resp_data["audit_process_management_status"] = (
            updated_status is not None and "id" in updated_status
        )
        # 寄上級機關審核通知信給上級機關聯絡人
        results = await send_superior_notification_to_authority(
            audit_session_id=audit_session_id,
            audit_date=audit_process_management_task_data.get("audit_date"),
            fill_date_from=audit_process_management_task_data.get("fill_date_from"),
            fill_date_to=audit_process_management_task_data.get("fill_date_to"),
            audit_process_management_task_id=str(audit_process_management_task_id),
        )

        resp_data["mail_notify_superior_agencies"] = len(results) > 0

    return resp_data


async def upsert_higher_authority_audit_process_management_improvement_entries_service(
    audit_process_management_task_id: UUID,
    is_completed: bool,
    audit_process_management_improvement_entry_review: list,
) -> UpsertAuditProcessManagementTaskDataResponse:
    """
    更新上級機關審核 > 審核頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id(UUID): 管考作業 ID。
        is_completed(Boolean):是否送出。
        audit_process_management_improvement_entry_review(List): 機關審核事項。
    回傳:
       dict: 包含管考作業 ID、更新對機關註解、待改善事項、機關審核事項，以及機關聯絡人是否成功。
    """
    resp_data = {
        "audit_process_management_task_id": audit_process_management_task_id,
        "audit_process_management_status": False,
    }
    reject = False
    disagree_item_list = []
    # 0. 先用 task_id 去撈對應的 status
    async with get_gql_client() as c:
        audit_process_management_task_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_by_id.gql",
            {"id": str(audit_process_management_task_id)},
        )
    audit_process_management_task_data = audit_process_management_task_resp.get(
        "audit_process_management_task"
    )[0]
    audit_process_management_status_id = audit_process_management_task_data.get(
        "audit_process_management_status_id"
    )
    async with get_gql_client() as c:
        audit_process_management_status_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_status_by_id.gql",
            {"id": str(audit_process_management_status_id)},
        )
    audit_process_management_status_data = audit_process_management_status_resp.get(
        "audit_process_management_status_by_pk"
    )

    if audit_process_management_status_data.get("audited_agency_submit_date") is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="受稽機關尚未送出，暫時無法審核",
        )

    # 1.如果前端有送audit_process_management_improvement_entry_review，則更新機關審核事項。
    if audit_process_management_improvement_entry_review:
        # 如果送審的是上級機關且管考狀態已送出上級機關審核，會直接回傳錯誤訊息
        if audit_process_management_status_data.get(
            "audited_superior_agency_submit_date"
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="上級機關已送出，無法再次審核",
            )
        async with get_gql_client() as c:
            audit_process_management_improvement_entry_review_list_resp = await c.execute(
                "app/audit_process_management/gql/upsert_audit_process_management_improvement_entry_reviews.gql",
                {"objects": audit_process_management_improvement_entry_review},
            )
        resp_data["audit_process_management_improvement_entry_review"] = (
            audit_process_management_improvement_entry_review_list_resp is not None
            and "insert_audit_process_management_improvement_entry_review"
            in audit_process_management_improvement_entry_review_list_resp
            and audit_process_management_improvement_entry_review_list_resp[
                "insert_audit_process_management_improvement_entry_review"
            ]["affected_rows"]
            > 0
        )
    if is_completed:
        # 統計是否有 reject 和 被審為不同意的待審核項目
        for item in audit_process_management_improvement_entry_review:
            if not item["review_status"]:
                disagree_item_list.append(
                    item.get("audit_process_management_improvement_entry_id")
                )
                reject = True
        # 利用audit_process_management_task_id獲取audit_process_management_status_id
        audit_session_id = audit_process_management_task_data.get("audit_session_id")
        admin_submit_date = audit_process_management_status_data.get(
            "admin_submit_date"
        )
        updating_audit_process_management_status = {}
        # 上級機關審核/主管機關審核
        if audit_process_management_improvement_entry_review:
            updating_audit_process_management_status[
                "audited_superior_agency_submit_date"
            ] = "now()"
            updating_audit_process_management_status[
                "audited_superior_agency_review_status"
            ] = (
                3 if reject else 2
            )  # 受稽上級機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            updating_audit_process_management_status[
                "audited_competent_authority_review_status"
            ] = (
                0 if reject else 1
            )  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            updating_audit_process_management_status["audited_process_status"] = (
                4 if reject else 2
            )  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成 4-上級幾管審核退回 5-主管機關審核退回
            if not reject:
                # 寄主管機關審核通知信給主管機關聯絡人
                results = await send_competent_notification_to_authority(
                    audit_session_id=audit_session_id,
                    audit_date=audit_process_management_task_data.get("audit_date"),
                    fill_date_from=audit_process_management_task_data.get(
                        "fill_date_from"
                    ),
                    fill_date_to=audit_process_management_task_data.get("fill_date_to"),
                    audit_process_management_task_id=str(
                        audit_process_management_task_id
                    ),
                )
                resp_data["mail_notify_competent_agencies"] = len(results) > 0
        updated_status = await update_audit_process_management_status_by_id(
            audit_process_management_status_id, updating_audit_process_management_status
        )

        resp_data["audit_process_management_status"] = (
            updated_status is not None and "id" in updated_status
        )
        if reject:
            # 如果reject為true，代表列表中有不同意的選項，且將不同意的item放置在 disagree_item_list
            # 複製一個新的 audit_process_management_status
            async with get_gql_client() as c:
                resp = await c.execute(
                    "app/audit_process_management/gql/create_audit_process_management_status.gql",
                    {
                        "object": {
                            "audit_session_id": audit_session_id,
                            "admin_submit_date": admin_submit_date,
                            "audit_process_management_task_id": audit_process_management_task_id,
                        },
                    },
                )
            # 取得新增的管考作業狀態
            created_audit_process_management_status = resp.get(
                "insert_audit_process_management_status_one"
            )
            # 更新audit_process_management_task的audit_process_management_status_id
            updating_audit_process_management_task_data = {
                "audit_process_management_status_id": created_audit_process_management_status.get(
                    "id"
                )
            }
            updated_audit_process_management_task = await update_audit_process_management_task_by_id(
                id=audit_process_management_task_id,
                updating_audit_process_management_task=updating_audit_process_management_task_data,
            )

            resp_data["audit_process_management_task"] = (
                updated_audit_process_management_task is not None
                and "id" in updated_audit_process_management_task
            )

            duplicated_entries = await duplicate_audit_process_management_improvement_entries(
                entries=disagree_item_list,
                audit_process_management_status_id=created_audit_process_management_status.get(
                    "id"
                ),
            )

            if not duplicated_entries:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="不同意的待辦事項副本建立失敗",
                )

            # 寄主管機關審核不同意給受管考機關
            results = await send_agree_notification_to_authority(
                audit_session_id=audit_session_id,
                audit_date=audit_process_management_task_data.get("audit_date"),
                fill_date_from=audit_process_management_task_data.get("fill_date_from"),
                fill_date_to=audit_process_management_task_data.get("fill_date_to"),
                audit_process_management_task_id=str(audit_process_management_task_id),
                is_agree=False,
                type="higher_authority",
            )

            resp_data["mail_notify_agree_authority_agencies"] = len(results) > 0
    return resp_data


async def duplicate_audit_process_management_improvement_entries(
    entries: list[UUID], audit_process_management_status_id: UUID
) -> list[UUID]:
    duplicated_entries = []
    for id in entries:
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/audit_process_management/gql/get_audit_process_management_improvement_entry_by_id.gql",
                {
                    "id": id,
                },
            )
        entry = resp.get("audit_process_management_improvement_entry")[0]

        creating_entry = {
            "document_entry_id": entry.get("document_entry_id"),
            "document_entry_type": entry.get("document_entry_type"),
            "audit_process_management_task_id": entry.get(
                "audit_process_management_task_id"
            ),
            "audit_process_management_status_id": audit_process_management_status_id,
        }

        duplicated_entry = await create_audit_process_management_improvement_entry(
            creating_entry
        )

        if duplicated_entry and "id" in duplicated_entry:
            duplicated_entries.append(duplicated_entry.get("id"))
    return duplicated_entries


async def upsert_central_authority_audit_process_management_improvement_entries_service(
    audit_process_management_task_id: UUID,
    is_completed: bool,
    audit_process_management_improvement_entry_review: list,
) -> UpsertAuditProcessManagementTaskDataResponse:
    """
    更新管考作業>填寫頁面的資料。
    此函式會根據提供的管考作業場次狀態 ID，取得以下資料：

    參數:
        audit_process_management_task_id(UUID): 管考作業 ID。
        is_completed(Boolean):是否送出。
        authority_note(String):對機關註解。
        audit_process_management_improvement_entries(List): 待改善事項。
        audit_process_management_improvement_entry_review(List): 機關審核事項。
        audit_process_management_task_agencies(List): 機關聯絡人。
    回傳:
       dict: 包含管考作業 ID、更新對機關註解、待改善事項、機關審核事項，以及機關聯絡人是否成功。
    """
    resp_data = {
        "audit_process_management_task_id": audit_process_management_task_id,
        "audit_process_management_status": False,
        "is_completed": is_completed,
    }
    reject = False
    disagree_item_list = []
    # 0. 先用 task_id 去撈對應的 status
    async with get_gql_client() as c:
        audit_process_management_task_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_task_by_id.gql",
            {"id": str(audit_process_management_task_id)},
        )
    audit_process_management_task_data = audit_process_management_task_resp.get(
        "audit_process_management_task"
    )[0]
    audit_process_management_status_id = audit_process_management_task_data.get(
        "audit_process_management_status_id"
    )
    async with get_gql_client() as c:
        audit_process_management_status_resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_status_by_id.gql",
            {"id": str(audit_process_management_status_id)},
        )
    audit_process_management_status_data = audit_process_management_status_resp.get(
        "audit_process_management_status_by_pk"
    )

    # 受管考機關尚未填寫 或 上級機關尚未審核通過
    if (
        audit_process_management_status_data.get("audited_agency_submit_date") is None
        or audit_process_management_status_data.get(
            "audited_superior_agency_submit_date"
        )
        is None
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="前面的流程尚未跑完，主管機關暫時無法審核",
        )

    # 如果主管機關已審核過，會直接回傳錯誤訊息
    if audit_process_management_status_data.get(
        "audited_competent_authority_submit_date"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="主管機關已完成審核，無法再次審核",
        )

    # 1.如果前端有送audit_process_management_improvement_entry_review，則更新機關審核事項。
    if audit_process_management_improvement_entry_review:
        async with get_gql_client() as c:
            audit_process_management_improvement_entry_review_list_resp = await c.execute(
                "app/audit_process_management/gql/upsert_audit_process_management_improvement_entry_reviews.gql",
                {"objects": audit_process_management_improvement_entry_review},
            )
        resp_data["audit_process_management_improvement_entry_review"] = (
            audit_process_management_improvement_entry_review_list_resp is not None
            and "insert_audit_process_management_improvement_entry_review"
            in audit_process_management_improvement_entry_review_list_resp
            and audit_process_management_improvement_entry_review_list_resp[
                "insert_audit_process_management_improvement_entry_review"
            ]["affected_rows"]
            > 0
        )
    if is_completed:
        # 利用audit_process_management_task_id獲取audit_process_management_status_id
        audit_session_id = audit_process_management_task_data.get("audit_session_id")
        admin_submit_date = audit_process_management_status_data.get(
            "admin_submit_date"
        )

        # 如果機關填寫送出填寫完成
        updating_audit_process_management_status = {}
        # 上級機關審核/主管機關審核
        if audit_process_management_improvement_entry_review:
            for item in audit_process_management_improvement_entry_review:
                if not item["review_status"]:
                    disagree_item_list.append(
                        item.get("audit_process_management_improvement_entry_id")
                    )
                    reject = True

            updating_audit_process_management_status[
                "audited_competent_authority_submit_date"
            ] = "now()"
            updating_audit_process_management_status[
                "audited_competent_authority_review_status"
            ] = (
                3 if reject else 2
            )  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
            updating_audit_process_management_status["audited_process_status"] = (
                5
                if reject
                else 3  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成 4-上級幾管審核退回 5-主管機關審核退回
            )

            if not reject:
                # 寄主管機關審核同意給受管考機關
                results = await send_agree_notification_to_authority(
                    audit_session_id=audit_session_id,
                    audit_date=audit_process_management_task_data.get("audit_date"),
                    fill_date_from=audit_process_management_task_data.get(
                        "fill_date_from"
                    ),
                    fill_date_to=audit_process_management_task_data.get("fill_date_to"),
                    audit_process_management_task_id=str(
                        audit_process_management_task_id
                    ),
                    is_agree=True,
                    type="central_authority",
                )
                resp_data["mail_notify_agree_authority_agencies"] = len(results) > 0
        # 更新管考狀態
        updated_status = await update_audit_process_management_status_by_id(
            audit_process_management_status_id, updating_audit_process_management_status
        )

        resp_data["audit_process_management_status"] = (
            updated_status is not None and "id" in updated_status
        )
        if reject:
            # 如果reject為true，代表列表中有不同意的選項，且將不同意的item放置在 disagree_item_list
            # 複製一個新的 audit_process_management_status
            async with get_gql_client() as c:
                resp = await c.execute(
                    "app/audit_process_management/gql/create_audit_process_management_status.gql",
                    {
                        "object": {
                            "audit_session_id": audit_session_id,
                            "admin_submit_date": admin_submit_date,
                            "audit_process_management_task_id": audit_process_management_task_id,
                        },
                    },
                )
            # 取得新增的管考作業狀態
            created_audit_process_management_status = resp.get(
                "insert_audit_process_management_status_one"
            )
            # 更新audit_process_management_task的audit_process_management_status_id
            updating_audit_process_management_task_data = {
                "audit_process_management_status_id": created_audit_process_management_status.get(
                    "id"
                )
            }
            updated_audit_process_management_task = await update_audit_process_management_task_by_id(
                id=audit_process_management_task_id,
                updating_audit_process_management_task=updating_audit_process_management_task_data,
            )

            resp_data["audit_process_management_task"] = (
                updated_audit_process_management_task is not None
                and "id" in updated_audit_process_management_task
            )

            duplicated_entries = await duplicate_audit_process_management_improvement_entries(
                entries=disagree_item_list,
                audit_process_management_status_id=created_audit_process_management_status.get(
                    "id"
                ),
            )

            if not duplicated_entries:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="不同意的待辦事項副本建立失敗",
                )

            # 寄主管機關審核不同意給受管考機關
            results = await send_agree_notification_to_authority(
                audit_session_id=audit_session_id,
                audit_date=audit_process_management_task_data.get("audit_date"),
                fill_date_from=audit_process_management_task_data.get("fill_date_from"),
                fill_date_to=audit_process_management_task_data.get("fill_date_to"),
                audit_process_management_task_id=str(audit_process_management_task_id),
                is_agree=False,
                type="central_authority",
            )
            resp_data["mail_notify_agree_authority_agencies"] = len(results) > 0
    return resp_data


async def get_audit_process_management_tasks_service(
    order_by: list[dict],
    year: int | None = None,
    authority_name: str | None = None,
    property_name: str | None = None,
    highter_name: str | None = None,
    central_name: str | None = None,
    audited_superior_agency_review_status: str | None = None,
    audited_competent_authority_review_status: str | None = None,
    audited_process_status: str | None = None,
    is_num_of_keep_trace_bigger_zero: bool | None = None,
    page: int = 1,
    page_num: int = 10,
) -> AuditProcessManagementTaskActionResponse:
    """
    管考作業 > 管考列表的畫面
    整理查詢的條件
    search_query 針對主表 audit_process_management_task
    audit_process_management_status_query 針對 audit_process_management_status
    """
    search_query = {"is_deleted": {"_eq": False}}
    audit_process_management_status_query = {}
    if audited_superior_agency_review_status is not None:
        audit_process_management_status_query.update(
            {
                "audited_superior_agency_review_status": {
                    "_eq": audited_superior_agency_review_status
                }
            }
        )
    if audited_competent_authority_review_status is not None:
        audit_process_management_status_query.update(
            {
                "audited_competent_authority_review_status": {
                    "_eq": audited_competent_authority_review_status
                }
            }
        )
    if audited_process_status is not None:
        audit_process_management_status_query.update(
            {"audited_process_status": {"_eq": audited_process_status}}
        )
    if audit_process_management_status_query:
        search_query.update(
            {"audit_process_management_status": audit_process_management_status_query}
        )
    if authority_name:
        search_query.update({"authority_name": {"_eq": authority_name}})
    if property_name:
        search_query.update({"property_name": {"_eq": property_name}})
    if highter_name:
        search_query.update({"highter_name": {"_eq": highter_name}})
    if central_name:
        search_query.update({"central_name": {"_eq": central_name}})
    if year:
        search_query.update({"year": {"_eq": year}})
    if is_num_of_keep_trace_bigger_zero:
        search_query.update({"num_of_keep_trace": {"_gt": 0}})

    # 根據 查詢條件打 query的 gql
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_tasks_with_page.gql",
            {
                "where": search_query,
                "limit": page_num,
                "offset": (page - 1) * page_num,
                "order_by": order_by,
            },
        )
    count = resp["audit_process_management_task_aggregate"]

    audit_process_management_tasks = resp.get("audit_process_management_task")

    results = []

    # 根據每一個 audit_process_management_task 的 id 取得對應的 audit_process_management_improvement_entries
    # 目的是為了計算管考作業的項目中所有的 已完成、尚未填寫、需要持續追蹤 的數量
    for audit_process_management_task in audit_process_management_tasks:
        # 對應 schema.py裡面的 AuditProcessManagementTaskActionResponse的 audit_process_management_tasks
        audit_process_management_status = audit_process_management_task.get(
            "audit_process_management_status"
        )

        results.append(
            AuditProcessManagementTaskRecord(
                id=audit_process_management_task.get("id"),
                year=audit_process_management_task.get("year"),
                audit_date=audit_process_management_task.get("audit_date"),
                fill_date_from=audit_process_management_task.get("fill_date_from"),
                fill_date_to=audit_process_management_task.get("fill_date_to"),
                on_site_audit_date=audit_process_management_task.get(
                    "on_site_audit_date"
                ),
                authority_id=audit_process_management_task.get("authority_id"),
                authority_name=audit_process_management_task.get("authority_name"),
                highter_name=audit_process_management_task.get("highter_name"),
                higher_oid=audit_process_management_task.get("higher_oid"),
                central_name=audit_process_management_task.get("central_name"),
                central_oid=audit_process_management_task.get("central_oid"),
                property_name=audit_process_management_task.get("property_name"),
                audit_session_id=audit_process_management_task.get("audit_session_id"),
                audit_method=audit_process_management_task.get("audit_method"),
                authority_oid=audit_process_management_task.get("authority_oid"),
                security_level=audit_process_management_task.get("security_level"),
                audit_category=audit_process_management_task.get("audit_category"),
                audit_process_management_status_id=audit_process_management_task.get(
                    "audit_process_management_status_id"
                ),
                authority_note=(
                    ""
                    if not audit_process_management_task.get("authority_note")
                    else audit_process_management_task.get("authority_note")
                ),
                authority_type_name=audit_process_management_task.get(
                    "authority_type_name", ""
                ),
                num_of_filled=audit_process_management_task.get("num_of_filled"),
                num_of_not_filled=audit_process_management_task.get(
                    "num_of_not_filled"
                ),
                num_of_keep_trace=audit_process_management_task.get(
                    "num_of_keep_trace"
                ),
                audited_superior_agency_review_status=audit_process_management_status.get(
                    "audited_superior_agency_review_status"
                ),
                audited_competent_authority_review_status=audit_process_management_status.get(
                    "audited_competent_authority_review_status"
                ),
                audited_process_status=audit_process_management_status.get(
                    "audited_process_status"
                ),
                admin_submit_date=audit_process_management_status.get(
                    "admin_submit_date"
                ),  # 管理員送出日期
                audited_agency_submit_date=audit_process_management_status.get(
                    "audited_agency_submit_date"
                ),  # 受稽機關送出日期
                audited_superior_agency_submit_date=audit_process_management_status.get(
                    "audited_superior_agency_submit_date"
                ),  # 受稽上級機關送出日期
                audited_competent_authority_submit_date=audit_process_management_status.get(
                    "audited_competent_authority_submit_date"
                ),  # 受稽主管機關送出日期
            )
        )

    # 回傳結構要符合 AuditProcessManagementTaskActionResponse
    return {
        "page": page,
        "page_total": math.ceil(count["aggregate"]["count"] / page_num),
        "audit_process_management_tasks": results,
    }


async def get_audit_process_management_status_by_id(
    id: UUID,
) -> LatestAuditProcessManagementStatus:
    """根據管考 id取得最新一筆管考狀態"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_status_by_id.gql",
            {
                "id": str(id),
            },
        )

    audit_process_management_status = resp.get("audit_process_management_status_by_pk")
    if not audit_process_management_status:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="管考狀態不存在",
        )

    return audit_process_management_status


async def get_audit_process_management_improvement_entries_by_status_id_and_self_evaluation(
    audit_session_id,
    self_evaluation,
) -> list[ReControlAuditProcessManagementImprovementEntry]:
    """取出管考底下所有持續追蹤的待改善事項"""

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_improvement_entries_by_status_id_and_self_evaluation.gql",
            {
                "audit_session_id": str(audit_session_id),
                "self_evaluation": self_evaluation,
            },
        )
    audit_report_generators = resp.get("audit_report_generator")

    if not audit_report_generators:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="管考待改善事項不存在",
        )

    entries = []

    for report_generator in audit_report_generators:
        entries.extend(
            report_generator.get("audit_process_management_improvement_entries", [])
        )

    return entries


async def create_audit_process_management_improvement_entry(
    creating_entry: CreatingAuditProcessManagementImprovementEntry,
) -> AuditProcessManagementImprovementEntry:
    """建立待改善事項"""

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/create_audit_process_management_improvement_entry.gql",
            {"object": creating_entry},
        )

    created_audit_process_management_improvement_entry = resp.get(
        "insert_audit_process_management_improvement_entry_one"
    )
    if not created_audit_process_management_improvement_entry:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="新增管考待改善項目失敗",
        )

    return created_audit_process_management_improvement_entry


async def sent_re_control_mail_by_audit_session_id_and_audit_date(
    audit_session_id: UUID, audit_date: date
) -> bool:
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session.gql",
            {"id": audit_session_id},
        )

    audit_sessions = resp.get("audit_sessions")
    if not audit_sessions:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="稽核場次不存在",
        )

    audit_session = audit_sessions[0]

    on_site_audit_date = date.fromisoformat(audit_session.get("on_site_audit_date"))

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_session_mgmt_by_year_code.gql",
            {"year": on_site_audit_date.year, "code": "audit_control_again"},
        )

    audit_document_mgmt = resp.get("audit_document_mgmt")

    if not audit_document_mgmt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="再管考通知信不存在"
        )

    email = audit_document_mgmt[0].get("audit_emails")[0]
    authority = audit_session.get("authority", {})

    template_params = fill_callback_url(
        {
            "audit_agency": authority.get("authority_name"),
            "audit_date": audit_date,
            "audit_central": f"上級機關: {authority.get('highter_name')}, 主管機關: {authority.get('central_name')}",
            "link_management_assessment": "/api/auidt/control",
        }
    )
    template_params["link_management_assessment"] = Markup(
        f'<a href="{template_params["link_management_assessment"]}">資安署稽核資料分析平臺</a>'
    )

    is_sent = await send_email(
        recipient=authority.get("email", ""),
        db_content=email.get("content"),
        subject=email.get("topic"),
        subject_params={
            "management_assessment_year": on_site_audit_date.year,
            "audit_agency": authority.get("authority_name"),
        },
        template_params=template_params,
    )

    return is_sent


async def re_control_audit_process_management_task_service(
    audit_process_management_task_id: UUID,
    audit_process_management_status_id: UUID,
    fill_date_from: date,
    fill_date_to: date,
    audit_date: date,
) -> AuditProcessManagementTask:
    """執行再管考的一系列邏輯"""

    # 1. 根據 audit_process_management_status_id 撈出最新一筆 audit_process_management_status
    status = await get_audit_process_management_status_by_id(
        audit_process_management_status_id
    )
    # 2. 建立一筆最新的管考狀態 audit_process_management_status
    newer_status = await create_audit_process_management_status_service(
        {
            "admin_submit_date": status.get("admin_submit_date"),
            "audit_session_id": str(status.get("audit_session_id")),
            "audit_process_management_task_id": audit_process_management_task_id,
        }
    )
    # 3. 更新 audit_process_management_task 的 audit_process_management_status_id, audit_date, fill_date_from, fill_date_to
    updated_task = await update_audit_process_management_task_by_id(
        id=audit_process_management_task_id,
        updating_audit_process_management_task={
            "audit_process_management_status_id": str(newer_status.get("id")),
            "audit_date": audit_date,
            "fill_date_from": fill_date_from,
            "fill_date_to": fill_date_to,
        },
    )
    # 3.1 用 task_id 拿 audit_session_id
    audit_session_id = await get_audit_session_id_by_audit_process_management_task_id(
        audit_process_management_task_id=updated_task.get("id")
    )

    enum_keep_trace = 2
    # 4.根據 audit_process_management_task_id and self_evaluation == 2(keep_trace) 撈出 audit_process_management_improvement_entries ，並依據 created_at desc 排序
    # 4. 每一個 document_entry_id 只撈出各自的最新一筆資料
    latest_audit_process_management_improvement_entries = await get_audit_process_management_improvement_entries_by_status_id_and_self_evaluation(
        audit_session_id=audit_session_id,
        self_evaluation=enum_keep_trace,
    )
    # 5. 再管考需 duplicate前次管考底下持續追蹤的 entry，但 status_id 是第二動建立的 status
    for entry in latest_audit_process_management_improvement_entries:
        duplicating_entry = {
            "document_entry_type": entry.get("document_entry_type", ""),
            "document_entry_id": entry.get("document_entry_id", ""),
            "audit_process_management_task_id": entry.get(
                "audit_process_management_task_id", ""
            ),
            "audit_process_management_status_id": newer_status.get("id", ""),
            "audit_improve_reason": entry.get("audit_improve_reason", ""),
            "audit_execution_description": entry.get("audit_execution_description", ""),
            "audit_proof_material": entry.get("audit_proof_material", ""),
            "audit_improve_schedule_date": entry.get("audit_improve_schedule_date", ""),
            "self_evaluation": entry.get(
                "self_evaluation", 2
            ),  # 自評 0: 尚未完成 1: 已完成 2: 持續追蹤
        }

        await create_audit_process_management_improvement_entry(
            creating_entry=duplicating_entry
        )

    # 6. 寄送再管考通知信
    is_sent = await sent_re_control_mail_by_audit_session_id_and_audit_date(
        audit_session_id=str(updated_task.get("audit_session_id")),
        audit_date=updated_task.get("audit_date"),
    )

    # 7. 回傳成功再管考的 audit_process_management_task
    return updated_task


async def get_audit_process_management_improvement_entry_history_by_id_service(
    id: UUID,
) -> GetAuditProcessManagementImprovementEntryHistoryDataResponse:
    """取得待改善項目的歷史紀錄
    1. 先用 entry id 拉出 task_id , document_entry_type, document_entry_id
    2. 用 task_id + document_entry_id 拉出所有歷史紀錄 塞到 hisotries
    3. 用 document_entry_type and document_entry_id 去 technical or onsite的 項目和分類 塞到 topic中
    4. 回傳完整的資訊 分成 topic and histories 兩個部分
    """
    resp_data = {"audit_process_management_improvement_entry_id": id}
    # 1. 利用`entry_id` 取得 entry的 audit_process_management_task_id, document_entry_type and document_entry_id
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_audit_process_management_improvement_entry_by_id.gql",
            {"id": id},
        )
    entry = resp.get("audit_process_management_improvement_entry", {})[0]
    task_id = entry.get("audit_process_management_task_id", "")
    document_entry_id = entry.get("document_entry_id", "")

    # 2. 用 task_id + document_entry_id 拉出所有歷史紀錄 塞到 hisotries
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_history_audit_process_management_improvement_entries_by_task_id_and_document_entry_id.gql",
            {"task_id": task_id, "document_entry_id": document_entry_id},
        )

    improvement_entries = resp.get("audit_process_management_improvement_entry", {})
    histories = []
    for improvement_entry in improvement_entries:
        result = {
            "id": improvement_entry.get("id"),
            "document_entry_id": improvement_entry.get("document_entry_id"),
            "document_entry_type": improvement_entry.get("document_entry_type"),
            "audit_proof_material": improvement_entry.get("audit_proof_material"),
            "audit_improve_schedule_date": improvement_entry.get(
                "audit_improve_schedule_date"
            ),
            "self_evaluation": improvement_entry.get("self_evaluation"),
            "audited_agency_submit_date": improvement_entry.get(
                "audit_process_management_status"
            ).get("audited_agency_submit_date"),
            "higher_review_status": "-",
            "higher_review_note": "-",
            "central_review_status": "-",
            "central_review_note": "-",
        }
        review_entries = improvement_entry.get(
            "audit_process_management_improvement_entry_reviews"
        )

        for review_entry in review_entries:
            review_status = review_entry.get("review_status")
            reviewer_type = review_entry.get("reviewer_type")
            review_note = review_entry.get("review_note")
            if reviewer_type == UserRole.higher_authority:
                result["higher_review_status"] = review_status
                result["higher_review_note"] = review_note
            else:
                result["central_review_status"] = review_status
                result["central_review_note"] = review_note

        histories.append(result)
    resp_data["histories"] = histories

    # 用 document_entry_id 去取出最新一筆 audit_process_management_improvement_entry的 發生原因和因應作為辦理情形
    # 並關聯 audit_report_generator取出分類與項目及其構面資訊
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_process_management/gql/get_top_history_improvement_entry_by_document_entry_id.gql",
            {"document_entry_id": document_entry_id},
        )
    audit_process_management_improvement_entry = resp.get(
        "audit_process_management_improvement_entry", {}
    )[0]
    audit_report_generator = audit_process_management_improvement_entry.get(
        "audit_report_generator", {}
    )

    resp_data["topic"] = {
        "category": audit_report_generator.get("audit_form_category", ""),
        "item": audit_report_generator.get("final_content", ""),
        "reason": audit_process_management_improvement_entry.get(
            "audit_improve_reason", ""
        ),
        "description": audit_process_management_improvement_entry.get(
            "audit_execution_description", ""
        ),
    }

    return resp_data
