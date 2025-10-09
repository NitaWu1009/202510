import logging
from datetime import date, timedelta
from uuid import UUID

from markupsafe import Markup

from app.audit_email.resources import fill_callback_url, get_mail_detail
from app.audit_email.schema import MailType
from app.audit_sessions.audit_sessions_graphql import (
    check_access_code_exists,
    insert_access_code,
)
from app.helper.code_generator import generate_secure_code, get_expiration_date
from app.helper.graphql.client import get_gql_client

from .audit_process_management_task_service import (
    get_audit_process_management_statuses_service,
    get_audit_process_management_tasks_service,
)
from .audit_session_service import (
    get_audit_session_by_id,
    get_audit_session_mail_detail_by_audit_session_id,
    get_audit_session_year,
)
from .authority_service import get_authority_by_audit_session_id, get_authority_by_id
from .cyber_attack_defense_exercise_management_service import (
    get_cyber_attack_defense_exercise_management_service,
)
from .document_service import (
    is_agency_all_filled_audit_session_notification_by_audit_session_id,
    is_cyber_security_status_report_uploaded_by_audit_session_id,
    is_editor_filled_audit_session_document_editor_fill_status,
)
from .email_sender import render_email_content, replace_subject, send_email, wrap_layout
from .schema import (
    ConsumeJobResponse,
    CreatingMailScheduleJob,
    MailScheduleJob,
    MailScheduleJobType,
)
from .second_party_audit_report_service import (
    get_second_party_audit_report_management_service,
)
from .social_engineering_exercise_service import (
    get_social_engineering_exercise_management_service,
)
from .user_service import (
    get_next_committees_by_audit_session_id_type,
    get_next_observers_by_audit_session_id,
)

logger = logging.getLogger(__name__)

job_type_description = {
    MailScheduleJobType.audit_session_notifications: "受稽機關稽催信",
    MailScheduleJobType.cyber_security_status_report: "資安現況簡報稽催信",
    MailScheduleJobType.pre_audit_committee: "行前通知委員稽催信",
    MailScheduleJobType.pre_audit_observer: "行前通知觀察員稽催信",
    MailScheduleJobType.pre_audit_committee_visitor: "行前通知觀摩人員稽催信",
    MailScheduleJobType.audit_control_reminder: "稽核管考稽催信",
    MailScheduleJobType.audit_control_review_reminder: "稽核管考審查稽催信",
    MailScheduleJobType.second_party_report_reminder: "第二方稽核報告填報稽催信",
    MailScheduleJobType.social_engineering_drill_reminder: "社交工程演練填報稽催信",
    MailScheduleJobType.network_attack_drill_reminder: "網路攻防演練填報稽催信",
}


async def update_mail_schedule_job_statuses(ids: list[UUID], status: str):
    """更新 job的狀態"""
    for id in ids:
        try:
            async with get_gql_client() as c:
                mail_schedule_job_resp = await c.execute(
                    "app/utils/gql/update_mail_schedule_job_status_by_id.gql",
                    {"id": str(id), "status": status},
                )

                if not mail_schedule_job_resp.get("update_mail_schedule_jobs_by_pk"):
                    raise Exception("job id 不存在")
        except Exception as e:
            logger.error(f"更新 mail schedule job的狀態發生錯誤: {e}")


async def create_audit_session_notifications_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增受稽機關稽催信 jobs"""
    # 換算日期，取得截止日期的三天前和一天前
    retrieved_date = date.fromisoformat(calculate_date)
    one_day_ago = retrieved_date - timedelta(days=1)
    three_days_ago = retrieved_date - timedelta(days=3)

    # 建立受稽機關稽催信 jobs
    await create_mail_schedule_jobs(
        [
            {
                "date": one_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.audit_session_notifications,
            },
            {
                "date": three_days_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.audit_session_notifications,
            },
        ]
    )


async def create_cyber_security_status_report_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 資安現況簡報稽催信 jobs"""
    # 換算日期，取得實地稽核日期的 15天前和 17天前
    retrieved_date = date.fromisoformat(calculate_date)
    fifteen_days_age = retrieved_date - timedelta(days=15)
    seventeen_days_age = retrieved_date - timedelta(days=17)

    # 建立資安現況簡報稽催信 jobs
    await create_mail_schedule_jobs(
        [
            {
                "date": fifteen_days_age,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.cyber_security_status_report,
            },
            {
                "date": seventeen_days_age,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.cyber_security_status_report,
            },
        ]
    )


async def create_pre_audit_committee_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 行前通知委員稽催信 jobs"""
    # 換算日期，取得實地稽核日期的 1天前和 3天前
    retrieved_date = date.fromisoformat(calculate_date)
    one_day_ago = retrieved_date - timedelta(days=1)
    three_days_ago = retrieved_date - timedelta(days=3)

    # 建立行前通知委員稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": one_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.pre_audit_committee,
            },
            {
                "date": three_days_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.pre_audit_committee,
            },
        ]
    )
    return jobs


async def create_pre_audit_observer_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 行前通知委員稽催信 jobs"""
    # 換算日期，取得實地稽核日期的 1天前和 3天前
    retrieved_date = date.fromisoformat(calculate_date)
    one_day_ago = retrieved_date - timedelta(days=1)
    three_days_ago = retrieved_date - timedelta(days=3)

    # 建立行前通知委員稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": one_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.pre_audit_observer,
            },
            {
                "date": three_days_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.pre_audit_observer,
            },
        ]
    )
    return jobs


async def create_audit_control_reminder_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 稽核管考稽催信 jobs"""
    # 換算日期，機關填寫截止日期的 20天前和 10天前
    retrieved_date = date.fromisoformat(calculate_date)
    ten_day_ago = retrieved_date - timedelta(days=10)
    twenty_days_ago = retrieved_date - timedelta(days=20)

    # 建立稽核管考稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": ten_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.audit_control_reminder,
            },
            {
                "date": twenty_days_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.audit_control_reminder,
            },
        ]
    )
    return jobs


async def create_audit_control_review_reminder_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 稽核管考審查稽催信 jobs"""
    # 換算日期，取得機關填寫送出日期的的 5天後
    retrieved_date = date.fromisoformat(calculate_date)
    five_day_after = retrieved_date + timedelta(days=5)

    # 建立稽核管考審查稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": five_day_after,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.audit_control_review_reminder,
            },
        ]
    )
    return jobs


async def create_second_party_report_reminder_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 第二方稽核報告填報稽催信 jobs"""
    # 換算日期，取得機關填寫送出日期的的 5天後
    retrieved_date = date.fromisoformat(calculate_date)
    three_day_ago = retrieved_date - timedelta(days=3)
    one_day_ago = retrieved_date - timedelta(days=1)

    # 建立第二方稽核報告填報稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": three_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.second_party_report_reminder,
            },
            {
                "date": one_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.second_party_report_reminder,
            },
        ]
    )
    return jobs


async def create_social_engineering_drill_reminder_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 社交工程演練填報稽催信 jobs"""
    # 換算日期，取得機關填寫送出日期的的 5天後
    retrieved_date = date.fromisoformat(calculate_date)
    three_day_ago = retrieved_date - timedelta(days=3)
    one_day_ago = retrieved_date - timedelta(days=1)

    # 建立社交工程演練填報稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": three_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.social_engineering_drill_reminder,
            },
            {
                "date": one_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.social_engineering_drill_reminder,
            },
        ]
    )
    return jobs


async def create_network_attack_drill_reminder_mail_schedule_job(
    resource_id: UUID,
    calculate_date: date,
    payload: dict,
) -> list[MailScheduleJob]:
    """新增 網路攻防演練填報稽催信 jobs"""
    # 換算日期，取得機關填寫送出日期的的 5天後
    retrieved_date = date.fromisoformat(calculate_date)
    three_day_ago = retrieved_date - timedelta(days=3)
    one_day_ago = retrieved_date - timedelta(days=1)

    # 建立稽催信 jobs
    jobs = await create_mail_schedule_jobs(
        [
            {
                "date": three_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.network_attack_drill_reminder,
            },
            {
                "date": one_day_ago,
                "resource_id": resource_id,
                "status": "pending",
                "payload": payload,
                "type": MailScheduleJobType.network_attack_drill_reminder,
            },
        ]
    )
    return jobs


async def create_mail_schedule_jobs(
    creating_mail_schedule_jobs: list[CreatingMailScheduleJob],
) -> list[MailScheduleJob]:
    """新增 mail schedule job"""
    try:
        async with get_gql_client() as c:
            mail_schedule_job_resp = await c.execute(
                "app/utils/gql/create_mail_schedule_job.gql",
                {"objects": creating_mail_schedule_jobs},
            )

        mail_schedule_jobs = mail_schedule_job_resp.get(
            "insert_mail_schedule_jobs"
        ).get("returning")
        if not mail_schedule_jobs:
            raise Exception("建立失敗")
        return mail_schedule_jobs
    except Exception as e:
        logger.error(f"建立稽催信 cronjob發生問題: {e}")


async def handle_today_pending_mail_schedule_jobs():
    """
    處理今日要寄得稽催信
    受稽機關稽催信: audit_session_notifications
    資安現況簡報稽催信: cyber_security_status_report
    行前通知委員稽催信: pre_audit_committee
    行前通知觀察員稽催信: pre_audit_observer
    行前通知觀摩人員稽催信: pre_audit_committee_visitor
    稽核管考稽催信: audit_control_reminder
    稽核管考審查稽催信: audit_control_review_reminder
    第二方稽核報告填報稽催信: second_party_report_reminder
    社交工程演練填報稽催信: social_engineering_drill_reminder
    網路攻防演練填報稽催信: network_attack_drill_reminder
    """
    consumer_map = {
        MailScheduleJobType.audit_session_notifications: consume_audit_session_notification_notify_mail_job,
        MailScheduleJobType.cyber_security_status_report: consume_cyber_security_status_report_notify_mail_job,
        MailScheduleJobType.pre_audit_observer: consume_pre_audit_observer_notify_mail_job,
        MailScheduleJobType.pre_audit_committee: consume_pre_audit_committee_notify_mail_job,
        MailScheduleJobType.pre_audit_committee_visitor: consume_pre_audit_committee_visitor_notify_mail_job,
        MailScheduleJobType.audit_control_reminder: consume_audit_control_reminder_notifiy_mail_job,
        MailScheduleJobType.audit_control_review_reminder: consume_audit_control_review_reminder_notifiy_mail_job,
        MailScheduleJobType.second_party_report_reminder: consume_second_party_report_reminder_notify_mail_job,
        MailScheduleJobType.social_engineering_drill_reminder: consume_social_engineering_drill_reminder_notify_mail_job,
        MailScheduleJobType.network_attack_drill_reminder: consume_network_attack_drill_reminder_notify_mail_job,
    }
    try:
        async with get_gql_client() as c:
            mail_schedule_jobs_resp = await c.execute(
                "app/utils/gql/get_mail_schedule_jobs_by_date_type_status.gql",
                {"date": date.today(), "status": "pending"},
            )

        mail_schedule_jobs = mail_schedule_jobs_resp.get("mail_schedule_jobs")
        mail_dict: dict[str, dict] = {}

        # 一個 job 是一個稽核場次對應的相關稽催信，如果無需寄信，則直接修改 job的 status為 done
        for job in mail_schedule_jobs:
            resource_id = str(job.get("resource_id"))
            job_type = job.get("type")
            logger.info(
                f"正在執行job({job.get('id')}, type: {job_type}, resource_id: {resource_id})"
            )

            # 改用 map 的方式呼叫 func
            consumer_func = consumer_map.get(job_type)
            if not consumer_func:
                logger.error(
                    f"不支援的 mail schedule job type: {job_type}, resource_id: {resource_id}"
                )
                continue

            rendered_results = []
            try:
                rendered_results = await consumer_func(job)
            except Exception as e:
                logger.error(f"執行 job({job.get('id')}) 發生錯誤: {e}")
            # 整理要寄給 email 的所有稽催信，
            # 整理到 contents裡面 -> 為了寄信要 append content
            # 整理到 descriptions -> 為了 logger 紀錄 debug 用
            # 整理到 job -> 為了把對應的 job 根據是否寄信來更新 job的狀態
            # 為了 cronjob可以彈性擴充，這段之後要想辦法抽到別的地方
            for result in rendered_results:
                job_id = result["id"]
                email = result["email"]
                content = result["content"]
                subject = result["subject"]
                attachments = result["attachments"]
                if email not in mail_dict:
                    mail_dict[email] = {
                        "contents": [],
                        "subject": subject,
                        "job_set": set(),
                        "descriptions": [],
                        "attachments": [],
                    }
                mail_dict[email]["contents"].append(content)
                mail_dict[email]["descriptions"].append(
                    f"{job_type_description.get(job_type, '未知稽催信')} (job_id: {job_id})"
                )
                mail_dict[email]["job_set"].add(job_id)
                mail_dict[email]["attachments"] += attachments

        # 整理完 job後，開始處理寄信流程
        # 為了 cronjob可以彈性擴充，這段之後要想辦法抽到別的地方
        for email, data in mail_dict.items():
            # 表示該信箱有多封稽催信要寄，所以把信件主旨 subject 改掉
            if len(data["contents"]) != 1:
                data["subject"] = "【資安稽核平臺】您有多封稽催通知，請盡速完成填報作業"
            job_ids = data["job_set"]
            combined_inner = "<br><br>".join(data["contents"])

            html_content = wrap_layout(
                subject=data["subject"], rendered_inner=combined_inner
            )
            retries = 3
            while retries > 0:
                is_sent = await send_email(
                    recipient=email,
                    subject=data["subject"],
                    html_content=html_content,
                    attachment_paths=data["attachments"],
                )

                if not is_sent:
                    retries -= 1
                else:
                    await update_mail_schedule_job_statuses(
                        ids=list(job_ids), status="done"
                    )
                    for description in mail_dict[email]["descriptions"]:
                        logger.info(f"{description}已完成寄信")
                    break
    except Exception as e:
        logger.error(f"執行 job({job.get('id')}) 發生錯誤: {e}")


async def consume_audit_session_notification_notify_mail_job(
    job: MailScheduleJob,
) -> list[ConsumeJobResponse]:
    """處理受稽機關稽催信"""
    job_id = job.get("id")
    logger.info(f"處理受稽機關稽催信 job_id: {job_id}")
    results = []

    try:
        audit_session_id = str(job.get("resource_id"))
        # 判斷是否除了 資安現況簡報稽催信: cyber_security_status_report 的文件都已填寫
        is_all_filled = (
            await is_agency_all_filled_audit_session_notification_by_audit_session_id(
                audit_session_id
            )
        )

        # 已填寫，就更新 job 狀態後回傳
        if is_all_filled:
            await update_mail_schedule_job_statuses(ids=[job_id], status="done")
            logger.info(
                f"處理受稽機關稽催信 job_id: {job_id}，已填寫無需寄信，更改 job 狀態為 done"
            )
            return results

        # 取得稽核場次年度
        audit_session_year = await get_audit_session_year(
            audit_session_id=audit_session_id
        )

        # 取得受稽機關收件人信箱
        authority = await get_authority_by_audit_session_id(audit_session_id)

        # 取得受稽機關填寫截止日期和附件
        audit_session_mail = await get_audit_session_mail_detail_by_audit_session_id(
            audit_session_id
        )

        # 取得受稽機關稽催信信件範本
        the_mail_detail = await get_mail_detail(
            year=audit_session_year.get("year"),
            mail_type=MailType.auditee_fill_reminder,
        )

        recipient = authority.get("email", "")
        template_params = fill_callback_url(
            {
                "over_date": audit_session_mail.get("over_date"),
                "link_place_fill": "",
            }
        )
        attachment_paths = audit_session_mail.get("attachments")
        template_params["link_place_fill"] = Markup(
            f'<a href="{template_params["link_place_fill"]}">資安署稽核資料分析平臺</a>'
        )

        # 取代並整理 content
        rendered = render_email_content(
            subject=the_mail_detail.topic,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        results.append(
            {
                "id": job_id,
                "attachments": attachment_paths,
                "email": recipient,
                "subject": the_mail_detail.topic,
                "content": rendered,
            }
        )
        return results
    except Exception as e:
        logger.error(f"處理受稽機關稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_cyber_security_status_report_notify_mail_job(
    job: MailScheduleJob,
) -> UUID:
    """處理資安現況簡報稽催信"""
    job_id = job.get("id")
    logger.info(f"處理資安現況簡報稽催信 job_id: {job_id}")

    try:
        results = []
        audit_session_id = str(job.get("resource_id"))
        # 判斷是否除了 資安現況簡報稽催信: cyber_security_status_report 的文件都已上傳
        is_filled = await is_cyber_security_status_report_uploaded_by_audit_session_id(
            audit_session_id
        )

        # 已填寫，就更新 job 狀態後回傳
        if is_filled:
            await update_mail_schedule_job_statuses(id=[job_id], status="done")
            logger.error(
                f"處理資安現況簡報稽催信 job_id: {job_id}，已填寫無需寄信，更改 job 狀態為 done"
            )
            return results

        # 取得稽核場次年度
        audit_session_year = await get_audit_session_year(
            audit_session_id=audit_session_id
        )

        # 取得受稽機關收件人信箱
        authority = await get_authority_by_audit_session_id(audit_session_id)

        # 取得受稽機關填寫截止日期和附件
        audit_session_mail = await get_audit_session_mail_detail_by_audit_session_id(
            audit_session_id
        )

        # 取得資安現況簡報稽催信信件範本
        the_mail_detail = await get_mail_detail(
            year=audit_session_year.get("year"),
            mail_type=MailType.security_status_presentation_reminder,
        )

        recipient = authority.get("email", "")
        subject = the_mail_detail.topic
        template_params = fill_callback_url(
            {
                "over_date": audit_session_mail.get("over_date"),
                "link_place_fill": "",
            }
        )
        template_params["link_place_fill"] = Markup(
            f'<a href="{template_params["link_place_fill"]}">資安署稽核資料分析平臺</a>'
        )

        attachment_paths = audit_session_mail.get("attachments")
        # 整理並取代信件內容
        rendered = render_email_content(
            subject=subject,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        results.append(
            {
                "id": job_id,
                "attachments": attachment_paths,
                "email": recipient,
                "subject": subject,
                "content": rendered,
            }
        )
        return results
    except Exception as e:
        logger.error(f"處理資安現況簡報稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_pre_audit_committee_visitor_notify_mail_job(
    job: MailScheduleJob,
) -> UUID:
    """處理行前通知觀摩人員稽催信"""
    job_id = job.get("id")
    logger.info(f"處理行前通知觀摩人員稽催信 job_id: {job_id}")
    # TODO 等觀摩人員 observation 都改完之後再來補這邊


async def consume_pre_audit_observer_notify_mail_job(
    job: MailScheduleJob,
) -> UUID:
    """處理行前通知觀察員稽催信"""
    job_id = job.get("id")
    logger.info(f"處理行前通知觀察員稽催信 job_id: {job_id}")
    try:
        audit_session_id = str(job.get("resource_id"))
        results = []
        next_observers = await get_next_observers_by_audit_session_id(
            audit_session_id=audit_session_id
        )

        for next_observer in next_observers:
            next_observer_id = next_observer.get("id")
            # 判斷 audit_session_document_editor_fill_status，根據 editor_id and editor_type

            is_fillted = (
                await is_editor_filled_audit_session_document_editor_fill_status(
                    audit_session_id=audit_session_id,
                    editor_id=next_observer_id,
                    editor_type="observer",
                )
            )

            # 已填寫，就更新 job 狀態後回傳
            if is_fillted:
                logger.info(
                    f"mail job({job_id}): 稽核場次({audit_session_id})的觀察員 next_observer.id: {next_observer_id} 已完成填寫行前通知，不用寄信"
                )
                await update_mail_schedule_job_statuses(ids=[job_id], status="done")
                continue

            # 取得稽核場次年度
            audit_session_year = await get_audit_session_year(
                audit_session_id=audit_session_id
            )

            # 取得受稽機關名稱
            authority = await get_authority_by_audit_session_id(audit_session_id)

            # 取得受稽機關稽催信信件範本
            the_mail_detail = await get_mail_detail(
                year=audit_session_year.get("year"),
                mail_type=MailType.observer_review_reminder,
            )

            # 生成安全唯一代碼
            code = generate_secure_code()

            # 檢查代碼是否已存在（額外安全措施）
            while await check_access_code_exists(code):
                # 如果代碼已存在，生成一個新代碼
                code = generate_secure_code()

            # 設定過期日期（30天後）
            expired_at = get_expiration_date(days=30)

            # 插入訪問代碼
            await insert_access_code(
                next_observer_id=next_observer_id, code=code, expired_at=expired_at
            )

            recipient = next_observer.get("email", "")
            subject = the_mail_detail.topic
            template_params = fill_callback_url(
                {
                    "audit_agency": authority.get("authority_name"),
                    "link_observer_fill_pre": "",
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
            template_params["link_observer_fill_pre"] = Markup(
                f'<a href="{template_params["link_observer_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )
            subject_params = {
                "audit_date": audit_session_year.get("on_site_audit_date"),
                "audit_agency": authority.get("authority_name"),
            }
            # 整理主旨和信件內容
            subject = replace_subject(subject=subject, subject_params=subject_params)
            rendered = render_email_content(
                subject=subject,
                db_content=the_mail_detail.content,
                template_params=template_params,
                with_layout=False,
            )
            # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
            results.append(
                {
                    "id": job_id,
                    "attachments": [],
                    "email": recipient,
                    "subject": subject,
                    "content": rendered,
                }
            )

        return results
    except Exception as e:
        logger.error(f"處理行前通知委員稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_pre_audit_committee_notify_mail_job(
    job: MailScheduleJob,
) -> UUID:
    """處理行前通知委員稽催信"""
    job_id = job.get("id")
    logger.info(f"處理行前通知委員稽催信 job_id: {job_id}")
    try:
        audit_session_id = str(job.get("resource_id"))
        results = []
        next_committees = await get_next_committees_by_audit_session_id_type(
            audit_session_id=audit_session_id, type="committee"
        )

        for next_committee in next_committees:
            next_committee_id = next_committee.get("id")
            # 判斷 audit_session_document_editor_fill_status，根據 editor_id and editor_type

            is_fillted = (
                await is_editor_filled_audit_session_document_editor_fill_status(
                    audit_session_id=audit_session_id,
                    editor_id=next_committee_id,
                    editor_type="committee",
                )
            )

            # 已填寫，就更新 job 狀態後回傳
            if is_fillted:
                logger.info(
                    f"mail job({job_id}): 稽核場次({audit_session_id})的稽核委員 next_committee.id: {next_committee_id} 已完成填寫行前通知，不用寄信"
                )
                await update_mail_schedule_job_statuses(id=[job_id], status="done")
                continue

            # 取得稽核場次年度
            audit_session_year = await get_audit_session_year(
                audit_session_id=audit_session_id
            )

            # 取得受稽機關名稱
            authority = await get_authority_by_audit_session_id(audit_session_id)

            # 取得受稽機關稽催信信件範本
            the_mail_detail = await get_mail_detail(
                year=audit_session_year.get("year"),
                mail_type=MailType.committee_review_reminder,
            )

            # 生成安全唯一代碼
            code = generate_secure_code()

            # 檢查代碼是否已存在（額外安全措施）
            while await check_access_code_exists(code):
                # 如果代碼已存在，生成一個新代碼
                code = generate_secure_code()

            # 設定過期日期（30天後）
            expired_at = get_expiration_date(days=30)

            # 插入訪問代碼
            await insert_access_code(
                next_committee_id=next_committee_id, code=code, expired_at=expired_at
            )

            recipient = next_committee.get("email", "")
            subject = the_mail_detail.topic
            template_params = fill_callback_url(
                {
                    "audit_agency": authority.get("authority_name"),
                    "link_member_fill_pre": "",
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
            template_params["link_member_fill_pre"] = Markup(
                f'<a href="{template_params["link_member_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )
            subject_params = {
                "audit_date": audit_session_year.get("on_site_audit_date"),
                "audit_agency": authority.get("authority_name"),
            }
            # 整理主旨和信件內容
            subject = replace_subject(subject=subject, subject_params=subject_params)
            rendered = render_email_content(
                subject=subject,
                db_content=the_mail_detail.content,
                template_params=template_params,
                with_layout=False,
            )
            # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
            results.append(
                {
                    "id": job_id,
                    "attachments": [],
                    "email": recipient,
                    "subject": subject,
                    "content": rendered,
                }
            )

        return results
    except Exception as e:
        logger.error(f"處理行前通知委員稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_audit_control_reminder_notifiy_mail_job(
    job: MailScheduleJob,
) -> list[ConsumeJobResponse]:
    """處理稽核管考稽催信"""
    job_id = job.get("id")
    logger.info(f"處理稽核管考稽催信 job_id: {job_id}")
    results = []

    try:
        audit_process_management_task_id = str(job.get("resource_id"))
        # 取得管考
        audit_process_management_tasks = (
            await get_audit_process_management_tasks_service(
                id=audit_process_management_task_id
            )
        )

        if not audit_process_management_tasks:
            raise Exception(
                f"audit_process_management_task({audit_process_management_task_id})不存在"
            )

        audit_process_management_task = audit_process_management_tasks[0]
        audit_process_management_status_id = audit_process_management_task.get(
            "audit_process_management_status_id"
        )
        # 取得管考狀態的 audited_agency_submit_date用來判斷受稽機關是否填寫， null -> 尚未填寫、 not null -> 有填寫
        audit_process_management_statuses = (
            await get_audit_process_management_statuses_service(
                id=audit_process_management_status_id
            )
        )
        audit_process_management_status = audit_process_management_statuses[0]

        # 已填寫，就更新 job 狀態後回傳
        if audit_process_management_status.get("audited_agency_submit_date"):
            await update_mail_schedule_job_statuses(ids=[job_id], status="done")
            logger.error(
                f"處理稽核管考稽催信 job_id: {job_id}，已填寫無需寄信，更改 job 狀態為 done"
            )
            return results

        authority_id = audit_process_management_task.get("authority_id")
        year = audit_process_management_task.get("year")

        # 取得受稽機關收件人信箱
        authority = await get_authority_by_id(authority_id)

        # 取得受稽機關稽催信信件範本
        the_mail_detail = await get_mail_detail(
            year=year,
            mail_type=MailType.audit_control_reminder,
        )
        #
        recipient = authority.get("email", "")

        # 取得最後要寄信的 emails
        emails = []
        emails.append(recipient)
        audit_agency = audit_process_management_task.get("authority_name")
        subject = the_mail_detail.topic
        subject_params = {
            "management_assessment_year": year,
            "audit_agency": audit_agency,
        }
        template_params = fill_callback_url(
            {
                "link_management_assessment": "",
                "audit_agency": audit_agency,
                "audit_date": audit_process_management_task.get("audit_date"),
                "management_assessment_filldate": f"{audit_process_management_task.get('fill_date_from')}-{audit_process_management_task.get('fill_date_to')}",
            }
        )
        template_params["link_management_assessment"] = Markup(
            f'<a href="{template_params["link_management_assessment"]}">資安署稽核資料分析平臺</a>'
        )

        # 整理主旨和信件內容
        subject = replace_subject(subject=subject, subject_params=subject_params)
        rendered = render_email_content(
            subject=subject,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        for email in emails:
            results.append(
                {
                    "id": job_id,
                    "attachments": [],
                    "email": email,
                    "subject": subject,
                    "content": rendered,
                }
            )
        return results
    except Exception as e:
        logger.error(f"處理稽核管考稽催信 job_id: {job_id} 發生問題: {e}")
        raise e


async def consume_audit_control_review_reminder_notifiy_mail_job(
    job: MailScheduleJob,
) -> list[ConsumeJobResponse]:
    """處理稽核管考審查稽催信"""
    job_id = job.get("id")
    logger.info(f"處理稽核管考審查稽催信 job_id: {job_id}")
    results = []

    try:
        audit_process_management_task_id = str(job.get("resource_id"))
        # 取得管考
        audit_process_management_tasks = (
            await get_audit_process_management_tasks_service(
                id=audit_process_management_task_id
            )
        )

        if not audit_process_management_tasks:
            raise Exception(
                f"處理稽核管考審查稽催信 job_id: {job_id}, audit_process_management_task 不存在"
            )

        audit_process_management_task = audit_process_management_tasks[0]
        audit_session_id = audit_process_management_task.get("audit_session_id")
        audit_process_management_status_id = audit_process_management_task.get(
            "audit_process_management_status_id"
        )
        # 取得管考狀態的 audited_agency_submit_date用來判斷受稽機關是否填寫， null -> 尚未填寫、 not null -> 有填寫
        audit_process_management_statuses = (
            await get_audit_process_management_statuses_service(
                id=audit_process_management_status_id
            )
        )
        audit_process_management_status = audit_process_management_statuses[0]
        audited_superior_agency_submit_date = audit_process_management_status.get(
            "audited_superior_agency_submit_date"
        )  # 上級機關送出審核時間
        audited_competent_authority_submit_date = audit_process_management_status.get(
            "audited_competent_authority_submit_date"
        )  # 主管機關送出審核的時間

        # 已填寫，就更新 job 狀態後回傳
        if (
            audited_superior_agency_submit_date
            and audited_competent_authority_submit_date
        ):
            await update_mail_schedule_job_statuses(ids=[job_id], status="done")
            logger.error(
                f"處理稽核管考審查稽催信 job_id: {job_id}，上級機關和主管機關已審核無需寄信，更改 job 狀態為 done"
            )
            return results

        authority_id = audit_process_management_task.get("authority_id")
        year = audit_process_management_task.get("year")

        # 取得受稽機關收件人的上級機關名稱和主管機關名稱
        authority = await get_authority_by_id(authority_id)

        # 最後寄信的信箱陣列
        emails = []

        # 上級機關尚未審核，需寄稽催信給上級機關連路人，需取出上級機關聯絡人
        if not audited_superior_agency_submit_date:
            # 判斷機關的機關類型
            # 公務機關 -> 寄給 higher_authority
            # 特定非公務機關 -> 寄給 central_authority
            authority_type = authority.get("authority_type")
            if (
                authority_type == "公務機關"
            ):  # type_name 公務機關 -> 鎖定 higher_name _eq authority_name
                queried_authority_id = authority.get("highter_authority_id")
            else:
                queried_authority_id = authority.get("central_authority_id")
            # 取得上級機關聯絡人的信箱

            queried_authority = await get_authority_by_id(
                authority_id=queried_authority_id
            )
            queried_recipient = queried_authority.get("email")
            emails.append(queried_recipient)

        # 主管機關尚未審核，需寄稽催信給主管機關連路人，需取出主管機關聯絡人
        if (
            audited_superior_agency_submit_date
            and not audited_competent_authority_submit_date
        ):
            # 主管機關聯絡人
            audit_session = await get_audit_session_by_id(audit_session_id)
            auditor_email = audit_session.get("auditor_email")
            emails.append(auditor_email)

        # 取得稽核管考審查稽催信信件範本
        the_mail_detail = await get_mail_detail(
            year=year,
            mail_type=MailType.audit_control_review_reminder,
        )

        audit_agency = audit_process_management_task.get("authority_name")
        subject = the_mail_detail.topic
        subject_params = {
            "management_assessment_year": year,
            "audit_agency": audit_agency,
        }
        template_params = fill_callback_url(
            {
                "link_management_assessment_sign1": "",
                "audit_agency": audit_agency,
                "audit_date": audit_process_management_task.get("audit_date"),
                "management_assessment_filldate": f"{audit_process_management_task.get('fill_date_from')}-{audit_process_management_task.get('fill_date_to')}",
            }
        )
        template_params["link_management_assessment_sign1"] = Markup(
            f'<a href="{template_params["link_management_assessment_sign1"]}">資安署稽核資料分析平臺</a>'
        )

        # 整理主旨和信件內容
        subject = replace_subject(subject=subject, subject_params=subject_params)
        rendered = render_email_content(
            subject=subject,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        for email in emails:
            results.append(
                {
                    "id": job_id,
                    "attachments": [],
                    "email": email,
                    "subject": subject,
                    "content": rendered,
                }
            )
        return results
    except Exception as e:
        logger.error(f"處理稽核管考審查稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_second_party_report_reminder_notify_mail_job(
    job: MailScheduleJob,
) -> list[ConsumeJobResponse]:
    """處理第二方稽核報告填報稽催信"""
    job_id = job.get("id")
    logger.info(f"處理第二方稽核報告填報稽催信 job_id: {job_id}")
    results = []

    try:
        second_party_audit_report_management_id = str(job.get("resource_id"))
        # 取得第二方稽核報告填報: second_party_audit_report_management
        second_party_audit_report_managements = (
            await get_second_party_audit_report_management_service(
                id=second_party_audit_report_management_id
            )
        )

        if not second_party_audit_report_managements:
            logger.error(
                f"第二方稽核報告填報({second_party_audit_report_management_id})不存在 job_id: {job_id}"
            )
            return results

        second_party_audit_report_management = second_party_audit_report_managements[0]
        fill_status = second_party_audit_report_management.get("fill_status")
        year = second_party_audit_report_management.get("year")
        authority_id = second_party_audit_report_management.get("authority_id")
        authority_name = second_party_audit_report_management.get("authority_name")

        # 已填寫，就更新 job 狀態後回傳
        if fill_status:
            await update_mail_schedule_job_statuses(ids=[job_id], status="done")
            logger.info(
                f"第二方稽核報告填報({second_party_audit_report_management_id}) job_id: {job_id}，已填寫無需寄信，更改 job 狀態為 done"
            )
            return results

        # 取得受稽機關收件人信箱
        authority = await get_authority_by_id(authority_id)

        # 取得受稽機關稽催信信件範本
        the_mail_detail = await get_mail_detail(
            year=year,
            mail_type=MailType.second_party_report_reminder,
        )

        recipient = authority.get("email", "")
        template_params = fill_callback_url(
            {
                "link_two": "",
            }
        )
        template_params["link_two"] = Markup(
            f'<a href="{template_params["link_two"]}">資安署稽核資料分析平臺</a>'
        )

        # 取得置換過變數的信件主旨
        subject = replace_subject(
            subject=the_mail_detail.topic,
            subject_params={
                "audit_agency": authority_name,
            },
        )

        # 取代並整理 content
        rendered = render_email_content(
            subject=subject,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        results.append(
            {
                "id": job_id,
                "attachments": [],
                "email": recipient,
                "subject": subject,
                "content": rendered,
            }
        )
        return results
    except Exception as e:
        logger.error(f"處理第二方稽核報告填報稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_social_engineering_drill_reminder_notify_mail_job(
    job: MailScheduleJob,
) -> list[ConsumeJobResponse]:
    """處理社交工程演練填報稽催信"""
    job_id = job.get("id")
    logger.info(f"處理社交工程演練填報稽催信 job_id: {job_id}")
    results = []

    try:
        social_engineering_exercise_management_id = str(job.get("resource_id"))
        # 取得社交工程演練填報
        social_engineering_exercise_managements = (
            await get_social_engineering_exercise_management_service(
                id=social_engineering_exercise_management_id
            )
        )

        if not social_engineering_exercise_managements:
            raise Exception(
                f"處理社交工程演練填報稽催信({social_engineering_exercise_management_id}) job_id: {job_id}, 社交工程演練填報不存在"
            )

        social_engineering_exercise_management = (
            social_engineering_exercise_managements[0]
        )
        # 取得年度
        social_engineering_year = social_engineering_exercise_management.get(
            "social_engineering_year"
        )
        authority_id = social_engineering_exercise_management.get("authority_id")
        authority_name = social_engineering_exercise_management.get("authority_name")
        is_fully_completed = social_engineering_exercise_management.get(
            "is_fully_completed"
        )
        # 已填寫，更新 job 狀態後回傳
        if is_fully_completed:
            await update_mail_schedule_job_statuses(ids=[job_id], status="done")
            logger.error(
                f"處理社交工程演練填報稽催信 job_id: {job_id}，已填寫無需寄信，更改 job 狀態為 done"
            )
            return results

        # 取得受稽機關收件人信箱
        authority = await get_authority_by_id(authority_id)

        recipient = authority.get("email", "")

        # 取得信件範本
        the_mail_detail = await get_mail_detail(
            year=social_engineering_year,
            mail_type=MailType.social_engineering_drill_reminder,
        )
        subject_params = {
            "audit_agency": authority_name,
        }
        template_params = fill_callback_url(
            {
                "link_social": "",
            }
        )
        template_params["link_social"] = Markup(
            f'<a href="{template_params["link_social"]}">資安署稽核資料分析平臺</a>'
        )

        # 整理主旨和信件內容
        subject = replace_subject(
            subject=the_mail_detail.topic, subject_params=subject_params
        )
        rendered = render_email_content(
            subject=subject,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        results.append(
            {
                "id": job_id,
                "attachments": [],
                "email": recipient,
                "subject": subject,
                "content": rendered,
            }
        )

        return results
    except Exception as e:
        logger.error(f"處理社交工程演練填報稽催信 job_id: {job_id} 發生問題: {e}")


async def consume_network_attack_drill_reminder_notify_mail_job(
    job: MailScheduleJob,
) -> list[ConsumeJobResponse]:
    """處理網路攻防演練填報稽催信"""
    job_id = job.get("id")
    logger.info(f"處理網路攻防演練填報稽催信 job_id: {job_id}")
    results = []

    try:
        cyber_attack_defense_exercise_management_id = str(job.get("resource_id"))
        # 取得 網路攻防演練管理總表
        cyber_attack_defense_exercise_managements = (
            await get_cyber_attack_defense_exercise_management_service(
                id=cyber_attack_defense_exercise_management_id
            )
        )

        if not cyber_attack_defense_exercise_managements:
            raise Exception(
                f"處理網路攻防演練填報稽催信 job_id: {job_id}, cyber_attack_defense_exercise_management 不存在"
            )

        cyber_attack_defense_exercise_management = (
            cyber_attack_defense_exercise_managements[0]
        )
        fill_status = cyber_attack_defense_exercise_management.get("fill_status")
        authority_id = cyber_attack_defense_exercise_management.get("authority_id")
        authority_name = cyber_attack_defense_exercise_management.get("authority_name")
        year = cyber_attack_defense_exercise_management.get("year")

        # 已填寫，就更新 job 狀態後回傳
        if fill_status:
            await update_mail_schedule_job_statuses(ids=[job_id], status="done")
            logger.error(
                f"處理網路攻防演練填報稽催信 job_id: {job_id}，已填寫無需寄信，更改 job 狀態為 done"
            )
            return results

        # 取得受稽機關收件人信箱
        authority = await get_authority_by_id(authority_id)
        recipient = authority.get("email", "")

        # 取得信件範本
        the_mail_detail = await get_mail_detail(
            year=year,
            mail_type=MailType.network_attack_drill_reminder,
        )

        # 取得最後要寄信的 emails
        subject_params = {
            "audit_agency": authority_name,
        }
        template_params = fill_callback_url(
            {
                "link_net": "",
            }
        )
        template_params["link_net"] = Markup(
            f'<a href="{template_params["link_net"]}">資安署稽核資料分析平臺</a>'
        )

        # 整理主旨和信件內容
        subject = replace_subject(
            subject=the_mail_detail.topic, subject_params=subject_params
        )
        rendered = render_email_content(
            subject=subject,
            db_content=the_mail_detail.content,
            template_params=template_params,
            with_layout=False,
        )
        # 整理要回傳給 handle_today_pending_mail_schedule_jobs 的結構
        results.append(
            {
                "id": job_id,
                "attachments": [],
                "email": recipient,
                "subject": subject,
                "content": rendered,
            }
        )
        return results
    except Exception as e:
        logger.error(f"處理網路攻防演練填報稽催信 job_id: {job_id} 發生問題: {e}")
