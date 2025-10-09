import logging
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from markupsafe import Markup

from app.helper.auth import verify_hasura_token
from app.helper.doc.resources import zip_attachments
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.utlis import get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.utils.document_service import (
    generate_attachment_bytes_io_by_user_id_audit_session_id_type_and_page,
    get_audit_session_document_file_type_id_by_id,
)
from app.utils.email_sender import send_email
from app.utils.file_service import export_checklist_pre_audit_notification_file

from .mail import (
    get_audit_session_include_auditors_authority_committees_by_id_and_next_committee_id,
    get_audit_session_include_auditors_authority_observatoins_by_id_and_next_observations_id,
    get_audit_session_include_auditors_authority_observers_by_id_and_next_observer_id,
    get_audit_session_include_auditors_authority_other_workers_by_id_and_audt_session_other_worker_id,
    get_mail_by_audit_session_id_and_mgmt_code,
)
from .pre_audit_notification import (
    get_checklist_entry_items_service,
    get_checklist_items_service,
    get_pre_audit_notification_audit_sessions_page_service,
    get_pre_audit_notification_filling_service,
    get_pre_notification_recipients_service,
)
from .schemas import (
    ChecklistPreAuditNotificationExportRequest,
    GetAuditSessionsResponse,
    GetPreNotificationRecipientsResponse,
    GetPreNotificationUserFillingsResponse,
    HasuraGetAuditSessionsPageReq,
    HasuraGetPreNotificationRecipientsReq,
    HasuraGetPreNotificationUserFillingReq,
    HasuraSendMailToRecipientsArgsReq,
    SendToPreAuditNotificationRecipientsResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer()


@router.get(
    "",
    name="pre audit notification:get audit sessions",
    response_model=GetAuditSessionsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_pre_audit_notification_audit_sessions_page_data(
    req: HasuraGetAuditSessionsPageReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditSessionsResponse:
    """
    Action事件，當用戶進到技術檢測頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可以填寫行前通知的場次。
    2. 根據 `authority_name, central_name, higher_name`，查詢 list_pre_audit_notifications
    3. 回傳包含符合規則的稽核場次。
    Args:
        req (HasuraGetAuditSessionsPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditSessionsResponse: 包含audit_sessions資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取稽核場次失敗，將返回 500 狀態碼。
    """
    try:
        limit = req.input.limit
        offset = req.input.offset
        sort_order = req.input.sort_order
        sort_by = req.input.sort_by
        authority_name = req.input.authority_name
        higher_name = req.input.higher_name
        central_name = req.input.central_name
        keyword = req.input.keyword

        result = await get_pre_audit_notification_audit_sessions_page_service(
            limit=limit,
            offset=offset,
            sort_order=sort_order,
            sort_by=sort_by,
            authority_name=authority_name,
            higher_name=higher_name,
            central_name=central_name,
            credentials=credentials,
            keyword=keyword,
        )

        return GetAuditSessionsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取稽核場次資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"處理稽核場次資料時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"處理稽核場次資料時發生錯誤: {str(e)}"
            logger.error(error_text)
        return GetAuditSessionsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/recipients",
    name="pre audit notification:get recipients",
    response_model=GetPreNotificationRecipientsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_pre_notification_recipients(
    req: HasuraGetPreNotificationRecipientsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetPreNotificationRecipientsResponse:
    """
    Action事件，當點擊稽核團隊行前通知 > 通知稽核委員/觀察員/觀摩人員，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可通知(is_selected 是 true 表示確定出席)的稽核委員或觀察員。
    2. 根據 `type`, `audit_session_id`，查詢 list_committees_by_session_id.gql
    or list_observers_by_session_id.gql or list_observations_by_session_id.gql
    3. type 只能接受 RecipientType.committee 或 RecipientType.observer。
    3. 回傳稽核委員 或 觀察員。
    Args:
        req (HasuraGetAuditSessionsPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetPreNotificationRecipientsResponse: 其中 data 為 PreNotificationRecipientsData
        data.recipients 為符合條件的稽核委員、觀摩人員或觀察員資料。
        data.authority_name 為受稽機關名稱。
    例如：
        {
            "authority_name": "衛生署", // 受稽機關名稱
            "recipients": [
                {
                    "next_id: "62d38b58-ea88-4934-800b-047567d04090",
                    "audit_session_next_id": "62d38b58-ea88-4934-800b-047567d04090",  // 稽核場次下一任稽核委員ID，寄信要帶入這個 id
                    "email": "test@gmail.com", // 下一任委員的 email，寄信要帶入這組 email
                    "name": "2025 下一任稽核委員" // 畫面上的委員姓名
                }
                ... // 更多符合條件的委員
            ]
        }
        or
        {
            "authority_name": "衛生署",
            "recipients": [
                {
                    "next_id: "62d38b58-ea88-4934-800b-047567d04090",
                    "audit_session_next_id": "729cfde2-3b21-420b-9370-e19ef7e4c522", // 稽核場次下一任觀察員ID，寄信要帶入這個 id
                    "email": "test@gmail.com", // 下一任觀察員的 email，寄信要帶入這組 email
                    "name": "頭號觀察員" // 畫面上的觀察員姓名
                }
            ]
        }
        or
        {
            "authority_name": "衛生署",
            "recipients": [
                {
                    "next_id: "62d38b58-ea88-4934-800b-047567d04090",
                    "audit_session_next_id": "729cfde2-3b21-420b-9370-e19ef7e4c522", // 稽核場次下一任觀察員ID，寄信要帶入這個 id
                    "email": "test@gmail.com", // 下一任觀察員的 email，寄信要帶入這組 email
                    "name": "頭號觀察員" // 畫面上的觀察員姓名
                }
            ]
        }
    Raises:
        HTTPException: 如果處理過程中發生獲取稽核場次失敗，將返回 500 狀態碼。
    """
    try:
        await check_user_perm(["pre-audit-notification-all-all"], credentials)
        recipient_type = req.input.type
        audit_session_id = req.input.audit_session_id

        result = await get_pre_notification_recipients_service(
            audit_session_id, recipient_type
        )

        system_msg = "獲取通知稽核委員成功"
        if recipient_type == "observer":
            system_msg = "獲取通知觀察員成功"
        elif recipient_type == "observation":
            system_msg = "獲取通知觀摩人員成功"
        elif recipient_type == "other_worker":
            system_msg = "獲取通知工作人員成功"

        return GetPreNotificationRecipientsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg=system_msg,
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        msg = "稽核委員"
        if req.input.type == "observation":
            msg = "觀摩人員"
        elif req.input.type == "observer":
            msg = "觀察員"
        elif req.input.type == "other_worker":
            msg = "其他工作人員"

        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"處理通知{msg}時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"處理通知{msg}時發生錯誤: {str(e)}"
            logger.error(error_text)
        return GetPreNotificationRecipientsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/filling",
    name="pre audit notification:get pre audit notification fillings",
    response_model=GetPreNotificationUserFillingsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_pre_audit_notification_filling(
    req: HasuraGetPreNotificationUserFillingReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetPreNotificationUserFillingsResponse:
    """
    Action事件，當用戶進到稽核團隊行前通知 > 填寫畫面(稽核委員、觀察員、觀摩人員)，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出稽核委員、觀察員、觀摩人員的填寫資料。
    2. 根據 `page_type`來區分是要進入哪個頁面，稽核委員 -> committee，觀察員 -> observer，觀摩人員 -> observation。
    3. 根據 `audit_session_id` 和 `user_id`，查詢 各自要填寫的表單，分別呼叫 get_pre_audit_committee_fills_by_audit_session_id_editor_id.gql
    get_pre_audit_observation_fills_by_audit_session_id_editor_id.gql、get_pre_audit_observer_fills_by_audit_session_id_editor_id.gql
    4. 三種類型的使用者回傳的資料結構為 audit_session_document -> checklist_document -> checklist_topics -> checklist_items -> checklist_entries
    5. 但稽核委員會在 checklist_entries底下多回傳資料結構： checklist_committee_review_opinion
    Args:
        req (HasuraGetPreNotificationUserFillingReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetPreNotificationUserFillingsResponse : 其中 data 為 ListPreNotificationUserFillingDataResponse
    Raises:
        HTTPException: 如果處理過程中發生獲取稽核場次失敗，將返回 500 狀態碼。
    """
    try:
        audit_session_id = str(req.input.audit_session_id)
        page_type = req.input.page_type
        queried_user_id = req.input.queried_user_id

        result = await get_pre_audit_notification_filling_service(
            audit_session_id,
            page_type,
            credentials,
            queried_user_id,
        )

        return GetPreNotificationUserFillingsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取行前通知填寫資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        msg = "稽核委員"
        if req.input.page_type == "observation":
            msg = "觀摩人員"
        elif req.input.page_type == "observer":
            msg = "觀察員"
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"取得{msg}資料時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"取得{msg}資料時發生錯誤: {str(e)}")
            error_text = str(e)

        return GetPreNotificationUserFillingsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"取得{msg}資料失敗: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/email/observers/send",
    name="pre audit notification:send email to observers",
    response_model=SendToPreAuditNotificationRecipientsResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_pre_audit_notification_mail_to_observers(
    req: HasuraSendMailToRecipientsArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> SendToPreAuditNotificationRecipientsResponse:
    """
    Action事件，當用戶進到行前通知 > 通知觀察員，選取完觀察員之後前端打Webhook給Hasura執行寄信動作。
    1. 該 action 會先撈信件內容 和 根據觀察員參數去撈信件要被取代的參數。
    2. 信件內容準備好之後會執行寄信動作，有成功寄出的委員會被填入回傳結構中的 recipients中
    Args:
        req (HasuraSendMailToRecipientsArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        SendToPreAuditNotificationRecipientsResponse: 回傳 system_msg_code、system_msg、timestamp 和 data 中的 recipients。
    Raises:
        HTTPException: 如果處理過程中發生處理寄信失敗則回傳 500。
    """
    try:
        await check_user_perm(["pre-audit-notification-all-all"], credentials)
        audit_session_id = str(req.input.audit_session_id)

        recipients = []

        the_mail = await get_mail_by_audit_session_id_and_mgmt_code(
            audit_session_id, "observer_pre_audit"
        )
        for recipient in req.input.recipients:
            the_mail_params = await get_audit_session_include_auditors_authority_observers_by_id_and_next_observer_id(
                audit_session_id, recipient.id
            )

            attachment_bytes_io = await generate_attachment_bytes_io_by_user_id_audit_session_id_type_and_page(
                user_id=recipient.id,
                audit_session_id=audit_session_id,
                type="next_observer",
                page="pre_audit_notifications",
            )

            the_mail_params["template_params"]["link_observation_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_observation_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )
            the_mail_params["template_params"]["link_observer_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_observer_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )

            zip_buffer = zip_attachments(attachment_bytes_io)

            is_sent = await send_email(
                recipient=recipient.email,
                subject=the_mail["topic"],
                db_content=the_mail["content"],
                template_params=the_mail_params["template_params"],
                subject_params=the_mail_params["subject_params"],
                attachment_bytes_io=[(zip_buffer, "data_export.zip")],
            )

            if is_sent:
                recipients.append(recipient)

        return SendToPreAuditNotificationRecipientsResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="寄信通知觀察員成功",
            timestamp=datetime.now(timezone.utc),
            data=recipients,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"處理寄信通知觀察員時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"處理寄信通知觀察員時發生錯誤: {str(e)}")
            error_text = str(e)
        return SendToPreAuditNotificationRecipientsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理寄信通知觀察員失敗: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/email/committees/send",
    name="pre audit notification:send email to committees",
    response_model=SendToPreAuditNotificationRecipientsResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_pre_audit_notification_mail_to_committees(
    req: HasuraSendMailToRecipientsArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> SendToPreAuditNotificationRecipientsResponse:
    """
    Action事件，當用戶進到行前通知 > 通知稽核委員，選取完委員之後前端打Webhook給Hasura執行寄信動作。
    1. 該 action 會先撈信件內容 和 根據委員參數去撈信件要被取代的參數。
    2. 信件內容準備好之後會執行寄信動作，有成功寄出的委員會被填入回傳結構中的 recipients中
    Args:
        req (HasuraSendMailToCommitteesArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        SendToPreAuditNotificationRecipientsResponse: 回傳 system_msg_code、system_msg、timestamp 和 data 中的 recipients。
    Raises:
        HTTPException: 如果處理過程中發生處理寄信失敗則回傳 500。
    """
    try:
        await check_user_perm(["pre-audit-notification-all-all"], credentials)
        audit_session_id = str(req.input.audit_session_id)

        recipients = []

        the_mail = await get_mail_by_audit_session_id_and_mgmt_code(
            audit_session_id, "committee_pre_audit"
        )

        for recipient in req.input.recipients:
            the_mail_params = await get_audit_session_include_auditors_authority_committees_by_id_and_next_committee_id(
                audit_session_id, recipient.id
            )

            attachment_bytes_io = await generate_attachment_bytes_io_by_user_id_audit_session_id_type_and_page(
                user_id=recipient.id,
                audit_session_id=audit_session_id,
                type="next_committee",
                page="pre_audit_notifications",
            )

            zip_buffer = zip_attachments(attachment_bytes_io)

            the_mail_params["template_params"]["link_member_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_member_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )

            is_sent = await send_email(
                recipient=recipient.email,
                subject=the_mail["topic"],
                db_content=the_mail["content"],
                template_params=the_mail_params["template_params"],
                subject_params=the_mail_params["subject_params"],
                attachment_bytes_io=[(zip_buffer, "data_export.zip")],
            )

            if is_sent:
                recipients.append(recipient)

        return SendToPreAuditNotificationRecipientsResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="寄信通知稽核委員成功",
            timestamp=datetime.now(timezone.utc),
            data=recipients,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"處理寄信通知稽核委員時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"處理寄信通知稽核委員時發生錯誤: {str(e)}")
            error_text = str(e)
        return SendToPreAuditNotificationRecipientsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理寄信通知稽核委員失敗: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/email/observations/send",
    name="pre audit notification:send email to observations",
    response_model=SendToPreAuditNotificationRecipientsResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_pre_audit_notification_mail_to_observations(
    req: HasuraSendMailToRecipientsArgsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> SendToPreAuditNotificationRecipientsResponse:
    """
    Action事件，當用戶進到行前通知 > 通知觀摩人員，選取完委員之後前端打Webhook給Hasura執行寄信動作。
    1. 該 action 會先撈信件內容 和 根據委員參數去撈信件要被取代的參數。
    2. 信件內容準備好之後會執行寄信動作，有成功寄出的委員會被填入回傳結構中的 recipients中
    Args:
        req (HasuraSendMailToRecipientsArgsReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        SendToPreAuditNotificationRecipientsResponse: 回傳 system_msg_code、system_msg、timestamp 和 data 中的 recipients。
    Raises:
        HTTPException: 如果處理過程中發生處理寄信失敗則回傳 500。
    """
    try:
        await check_user_perm(["pre-audit-notification-all-all"], credentials)
        audit_session_id = str(req.input.audit_session_id)

        recipients = []

        the_mail = await get_mail_by_audit_session_id_and_mgmt_code(
            audit_session_id, "observer_pre_audit"
        )

        for recipient in req.input.recipients:
            the_mail_params = await get_audit_session_include_auditors_authority_observatoins_by_id_and_next_observations_id(
                audit_session_id, recipient.id
            )

            attachment_bytes_io = await generate_attachment_bytes_io_by_user_id_audit_session_id_type_and_page(
                user_id=recipient.id,
                audit_session_id=audit_session_id,
                type="next_committee_visitor",
                page="pre_audit_notifications",
            )

            zip_buffer = zip_attachments(attachment_bytes_io)

            the_mail_params["template_params"]["link_observation_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_observation_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )
            the_mail_params["template_params"]["link_observer_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_observer_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )

            is_sent = await send_email(
                recipient=recipient.email,
                subject=the_mail["topic"],
                db_content=the_mail["content"],
                template_params=the_mail_params["template_params"],
                subject_params=the_mail_params["subject_params"],
                attachment_bytes_io=[(zip_buffer, "data_export.zip")],
            )

            if is_sent:
                recipients.append(recipient)

        for other_worker in req.input.other_workers:
            the_mail_params = await get_audit_session_include_auditors_authority_other_workers_by_id_and_audt_session_other_worker_id(
                audit_session_id, other_worker.id
            )

            attachment_bytes_io = await generate_attachment_bytes_io_by_user_id_audit_session_id_type_and_page(
                user_id=other_worker.id,
                audit_session_id=audit_session_id,
                type="audit_session_other_worker",
                page="pre_audit_notifications",
            )

            zip_buffer = zip_attachments(attachment_bytes_io)

            the_mail_params["template_params"]["link_observation_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_observation_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )
            the_mail_params["template_params"]["link_observer_fill_pre"] = Markup(
                f'<a href="{the_mail_params["template_params"]["link_observer_fill_pre"]}">資安署稽核資料分析平臺</a>'
            )

            is_sent = await send_email(
                recipient=other_worker.email,
                subject=the_mail["topic"],
                db_content=the_mail["content"],
                template_params=the_mail_params["template_params"],
                subject_params=the_mail_params["subject_params"],
                attachment_bytes_io=[(zip_buffer, "data_export.zip")],
            )

            if is_sent:
                recipients.append(recipient)

        return SendToPreAuditNotificationRecipientsResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg=f"寄信通知觀摩人員/工作人員，共{len(recipients)}人成功",
            timestamp=datetime.now(timezone.utc),
            data=recipients,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            logger.error(f"處理寄信通知觀摩人員/工作人員時發生錯誤: {e.detail}")
            error_text = e.detail
        else:
            logger.error(f"處理寄信通知觀摩人員/工作人員時發生錯誤: {str(e)}")
            error_text = str(e)
        return SendToPreAuditNotificationRecipientsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=f"處理寄信通知觀摩人員/工作人員失敗: {error_text}",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/export",
    name="pre audit notification: export checklist pre audit notification list",
)
async def export_checklist_pre_audit_notification_data(
    request: ChecklistPreAuditNotificationExportRequest,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出行前通知填寫資料為 Excel 檔案"""

    # 獲取篩選條件和檔案類型
    file_type = request.file_type  # 從請求中獲取檔案類型
    audit_session_document_id = request.audit_session_document_id
    page_type = request.page_type
    # 取得請求的用戶名稱，用於 PDF 浮水印
    user = await check_user_perm(["pre-audit-notification-all-all"], credentials)
    checklist_id = await get_audit_session_document_file_type_id_by_id(
        audit_session_document_id
    )
    # 取得查檢表資料
    checklists = await get_checklist_items_service(checklist_id)
    checklist_entries = await get_checklist_entry_items_service(
        audit_session_document_id, user.id
    )

    # 如果沒有資料，則返回404
    if len(checklists) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="沒有找到該查檢表",
        )
    # 建立指定格式檔案
    file_buffer = export_checklist_pre_audit_notification_file(
        checklists, checklist_entries, file_type, user.username, page_type
    )

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"主管機關審核資料庫-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    # 回傳檔案
    return StreamingResponse(
        file_buffer,
        media_type=media_type,
        headers=headers,
    )
