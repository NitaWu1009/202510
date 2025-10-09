import logging
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.core.config import MEDIA_DIR
from app.helper.auth import verify_hasura_token
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload
from app.helper.utlis import get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.utils.audit_session_service import (
    get_audit_session_mail_detail_by_audit_session_id,
)
from app.utils.cronjob_service import (
    create_audit_session_notifications_mail_schedule_job,
    create_cyber_security_status_report_mail_schedule_job,
    create_pre_audit_committee_mail_schedule_job,
    create_pre_audit_observer_mail_schedule_job,
)
from app.utils.email_sender import send_email

from .audit_session_document import (
    check_audit_session_document,
    create_audit_session_document,
    export_audit_authority_survey_status_file,
    get_audit_session_notification_audit_sessions_page_service,
    get_audit_session_notification_detail_page_service,
    get_audit_session_notification_document_detail_page_service,
    upload_audit_session_notification_attachments,
    upsert_audit_session_notification_document_detail_page_service,
    validate_and_import_audit_authority_survey_status_from_excel,
)
from .audit_session_mail import create_audit_session_mail, upload_attachments
from .schema import (
    AuditAuthoritySurveyStatusImportResult,
    AuditSessionMailResponse,
    AuditSessionNotificationUploadFileData,
    GetAuditSessionNotificationDetailDataResponse,
    GetAuditSessionNotificationDocumentDetailDataResponse,
    GetAuditSessionsResponse,
    HasuraGetAuditSessionNotificationDocumentDetailPageReq,
    HasuraGetAuditSessionNotificationsDetailPageReq,
    HasuraGetAuditSessionsPageReq,
    HasuraSendMailArgsReq,
    HasuraUpsertAuditSessionNotificationDocumentEntriesReq,
    UploadFileData,
    UpsertAuditSessionNotificationDocumentEntriesDataResponse,
    ValidateUUID,
)

router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


@router.post(
    "/email/send",
    name="audit session notifications:send email",
    response_model=AuditSessionMailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_mail(
    req: HasuraSendMailArgsReq,
    _: dict = Depends(verify_hasura_token),
) -> AuditSessionMailResponse:
    try:
        # save audit_session_mail
        audit_session_id = str(req.input.audit_session_id)

        # 檢查稽核場次是否存在
        async with get_gql_client() as c:
            check_resp = await c.execute(
                "app/audit_session_notifications/gql/get_audit_session.gql",
                {"id": str(audit_session_id)},
            )

        audit_session = check_resp.get("audit_sessions_by_pk")

        audit_session_mail = audit_session.get("audit_session_mail")
        audit_session_mail_id = audit_session_mail.get("id")
        authority = audit_session.get("authority")
        authority_email = authority.get("email", "")
        notify_status = audit_session.get("notify_status", False)
        if not audit_session_mail:
            logger.error("受稽機關通知信不存在")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="受稽機關通知信不存在",
            )

        # 取得 over_date 填寫截止日期
        audit_session_mail = await get_audit_session_mail_detail_by_audit_session_id(
            audit_session_id=str(audit_session_id)
        )
        over_date = audit_session_mail.get("over_date")
        attachment_paths = audit_session_mail.get("attachments")
        is_sent = None

        if not notify_status:
            # send mail
            retries = 3
            while retries > 0:
                is_sent = await send_email(
                    recipient=authority_email,
                    subject=req.input.topic,
                    frontend_content=req.input.content,
                    attachment_paths=attachment_paths,
                )

                if is_sent:
                    break
                else:
                    retries -= 1

        if is_sent:
            updating_audit_session = {"notify_status": True}
            # 修改 audit_session.notify_status
            async with get_gql_client() as c:
                resp = await c.execute(
                    "app/audit_session_notifications/gql/update_audit_session.gql",
                    {"id": str(audit_session_id), "set": updating_audit_session},
                )
            notify_status = True
            await create_audit_session_notifications_mail_schedule_job(
                resource_id=audit_session_id,
                calculate_date=over_date,
                payload={"over_date": over_date},
            )

        return {
            "id": audit_session_mail_id,
            "audit_session_id": audit_session_id,
            "topic": req.input.topic,
            "content": req.input.content,
            "authority_email": authority_email,
            "notify_status": notify_status,
        }
    except HTTPException as http_exc:
        logger.error(f"寄送受稽機關通知信發生錯誤: {http_exc.detail}")
        raise http_exc
    except Exception as e:
        logger.error(f"寄送受稽機關通知信發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"寄送受稽機關通知信發生錯誤: {e}",
        )


@router.post(
    "/files/upload",
    name="audit session notifications:upload attachments",
    status_code=status.HTTP_201_CREATED,
    response_model=list[UploadFileData],
)
async def upload_files(
    audit_session_mail_id: UUID | None = Form(None),
    id: UUID | None = Form(None),
    files: list[UploadFile] = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> list[UploadFileData]:
    """Upload files for an audit session"""
    results = await upload_attachments(
        audit_session_mail_id=audit_session_mail_id,
        files=files,
        credentials=credentials,
    )
    return results


@router.post(
    "/upload",
    name="audit session notifications:upload audit session notification file attachments",
    status_code=status.HTTP_201_CREATED,
    response_model=AuditSessionNotificationUploadFileData,
)
async def upload_audit_session_notification_files(
    audit_session_document_id: UUID = Form(...),
    files: UploadFile = File(...),
    id: UUID | None = Form(None),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuditSessionNotificationUploadFileData:
    """受稽機關通知文件"""
    results = await upload_audit_session_notification_attachments(
        id=id,
        audit_session_document_id=audit_session_document_id,
        files=[files],
        credentials=credentials,
    )
    return results


@router.get(
    "/file/{id}/download",
    name="audit sessions notification: download attachment file",
)
async def download_file(
    id: UUID,
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載附件"""

    # get attachment info
    async with get_gql_client() as client:

        # Update existing attachment
        result = await client.execute(
            "app/audit_session_notifications/gql/get_audit_session_notification_attachment_by_id.gql",
            {
                "id": id,
            },
        )
        attachment = result.get("audit_session_notification_attachments_by_pk")

    if not attachment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")
    fpath = MEDIA_DIR / attachment["fpath"]
    if not fpath.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    file = open(fpath, mode="rb")

    # add watermark
    if Path(fpath).suffix == FileType.pdf:
        now = get_dt_now_with_tz()
        file = add_watermark_to_pdf(
            BytesIO(file.read()), f"{user.username} {now.strftime('%Y-%m-%d %H:%M')}"
        )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(attachment["fname"])
        )
    }
    # TODO logs
    return StreamingResponse(file, headers=headers)


@router.post(
    "/trigger/mail",
    name="audit session notifications:create audit session mail",
    status_code=status.HTTP_201_CREATED,
    response_model=bool,
)
async def trigger_create_audit_session_mail(
    hasura_model_payload: HasuraModelPayload,
    _=Depends(auth_hasura_model),
) -> bool:
    """create audit session, then trigger event trigger_audit_session_mail_create create audit_session_mail"""
    is_created = await create_audit_session_mail(
        audit_session_id=hasura_model_payload.event.data["new"]["id"],
        on_site_audit_date=hasura_model_payload.event.data["new"]["on_site_audit_date"],
    )
    return is_created


@router.post(
    "/trigger/document",
    name="audit session notifications:create audit session document",
    status_code=status.HTTP_201_CREATED,
    response_model=bool,
)
async def trigger_create_audit_session_document(
    hasura_model_payload: HasuraModelPayload,
    _=Depends(auth_hasura_model),
) -> bool:
    """處理 Hasura 事件，當 audit_session 被創建時，觸發 trigger_audit_session_document_create 的事件
    並創建相應的 audit_session_document"""
    """
    處理 Hasura 事件，當 audit_session 被創建時觸發，並相應的 audit_session_document資料。
    1. 獲取 稽核場次查詢下列資訊 是否工控、是否技檢及機關類型
    2. 利用機關類型及年度去撈出相對應的checklist ex. 公務機關及非公務機關，查詢 get_checklist_by_year。
    3. 檢查稽核場次 是否技檢，若是則創建 受稽機關現況調查表（目前只支援創建這檔案）。
    4. 檢查稽核場次 是否工控，若是則創建 工業控制系統或運營科技資安稽核實地稽核紀錄表（目前只支援創建這檔案）。
    5. 將撈到的 `checklist` 和 `audit_authority_survey_status` 資料，建立 `audit_session_document`。
    6. 是否成功建立`audit_session_document`資料。
    Args:
        hasura_model_payload (HasuraModelPayload): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        bool: 是否成功建立`audit_session_document`資料。
    Raises:
        HTTPException: 如果處理過程中發生處理受稽機關通知文件失敗，將返回 500 狀態碼。
    """
    try:
        audit_session_id = hasura_model_payload.event.data["new"]["id"]
        on_site_audit_date = hasura_model_payload.event.data["new"][
            "on_site_audit_date"
        ]
        is_created = await create_audit_session_document(
            audit_session_id=audit_session_id,
            on_site_audit_date=on_site_audit_date,
        )

        # 新增 mail schedule job 等待 cronjob 觸發
        # 資安現況簡報稽催信(cyber_security_status_report)
        await create_cyber_security_status_report_mail_schedule_job(
            resource_id=audit_session_id, calculate_date=on_site_audit_date, payload={}
        )
        # 行前通知委員填寫稽催信(pre_audit_committee)、
        await create_pre_audit_committee_mail_schedule_job(
            resource_id=audit_session_id, calculate_date=on_site_audit_date, payload={}
        )
        # 觀察員填寫稽催信(pre_audit_observer)
        await create_pre_audit_observer_mail_schedule_job(
            resource_id=audit_session_id, calculate_date=on_site_audit_date, payload={}
        )
        # 觀摩人員填寫稽催信(pre_audit_committee_visitor)

        return is_created
    except Exception as e:
        logger.error(f"處理受稽機關通知文件時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="處理受稽機關通知文件失敗",
        )


@router.post(
    "/trigger/documents/checks",
    name="audit session notifications:check audit session document",
    status_code=status.HTTP_200_OK,
    response_model=bool,
)
async def trigger_create_audit_session_document(
    hasura_model_payload: HasuraModelPayload,
    _=Depends(auth_hasura_model),
) -> bool:
    """處理 Hasura 事件，當 audit_session 被創建時，觸發 trigger_audit_session_document_create 的事件
    並創建相應的 audit_session_document"""
    """
    處理 Hasura 事件，當 audit_session 被創建時觸發，並相應的 audit_session_document資料。
    1. 獲取 稽核場次查詢下列資訊 是否工控、是否技檢及機關類型
    2. 利用機關類型及年度去撈出相對應的checklist ex. 公務機關及非公務機關，查詢 get_checklist_by_year。
    3. 檢查稽核場次 是否技檢，若是則創建 受稽機關現況調查表（目前只支援創建這檔案）。
    4. 檢查稽核場次 是否工控，若是則創建 工業控制系統或運營科技資安稽核實地稽核紀錄表（目前只支援創建這檔案）。
    5. 將撈到的 `checklist` 和 `audit_authority_survey_status` 資料，建立 `audit_session_document`。
    6. 是否成功建立`audit_session_document`資料。
    Args:
        hasura_model_payload (HasuraModelPayload): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        bool: 是否成功建立`audit_session_document`資料。
    Raises:
        HTTPException: 如果處理過程中發生處理受稽機關通知文件失敗，將返回 500 狀態碼。
    """
    try:
        audit_session_id = hasura_model_payload.event.data["new"]["id"]
        on_site_audit_date = hasura_model_payload.event.data["new"][
            "on_site_audit_date"
        ]
        curr_is_industry_control = hasura_model_payload.event.data["new"][
            "is_industry_control"
        ]
        prev_is_industry_control = hasura_model_payload.event.data["old"][
            "is_industry_control"
        ]

        curr_is_tech_inspection = hasura_model_payload.event.data["new"][
            "is_tech_inspection"
        ]
        prev_is_tech_inspection = hasura_model_payload.event.data["old"][
            "is_tech_inspection"
        ]

        # 判斷是否有變更
        has_changes = (
            curr_is_industry_control != prev_is_industry_control
            or curr_is_tech_inspection != prev_is_tech_inspection
        )

        if has_changes:
            is_created = await check_audit_session_document(
                audit_session_id=audit_session_id,
                on_site_audit_date=on_site_audit_date,
                curr_is_tech_inspection=curr_is_tech_inspection,
                curr_is_industry_control=curr_is_industry_control,
            )

        return is_created
    except Exception as e:
        logger.error(f"處理受稽機關通知文件時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="處理受稽機關通知文件失敗",
        )


@router.get(
    "",
    name="audit session notification:get audit sessions",
    response_model=GetAuditSessionsResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_session_notification_audit_sessions_page_data(
    req: HasuraGetAuditSessionsPageReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditSessionsResponse:
    """
    Action事件，當用戶進到 受稽機關通知及填寫 場次列表，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面需要列出所有可以填寫稽核發現的場次。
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
        authority_name = req.input.authority_name
        higher_name = req.input.higher_name
        central_name = req.input.central_name
        year = req.input.year
        notify_status = req.input.notify_status
        sort_order = req.input.sort_order
        sort_by = req.input.sort_by
        keyword = req.input.keyword

        result = await get_audit_session_notification_audit_sessions_page_service(
            limit=limit,
            offset=offset,
            sort_order=sort_order,
            sort_by=sort_by,
            authority_name=authority_name,
            higher_name=higher_name,
            central_name=central_name,
            roc_year=year,
            notify_status=notify_status,
            credentials=credentials,
            keyword=keyword,
        )

        return GetAuditSessionsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取受稽機關場次列表資料成功",
            timestamp=datetime.now(timezone.utc),
            data=result,
        )
    except Exception as e:
        error_text = ""
        if isinstance(e, HTTPException):
            error_text = f"處理受稽機關場次列表資料時發生錯誤: {e.detail}"
            logger.error(error_text)
        else:
            error_text = f"處理受稽機關場次列表資料時發生錯誤: {str(e)}"
            logger.error(error_text)
        return GetAuditSessionsResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg=error_text,
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/detail",
    name="audit session notifications:get audit session notification detail page data",
    response_model=GetAuditSessionNotificationDetailDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_session_notifications_detail_page_data(
    req: HasuraGetAuditSessionNotificationsDetailPageReq,
    _: dict = Depends(verify_hasura_token),
) -> GetAuditSessionNotificationDetailDataResponse:
    """獲取該稽核場次通知，受稽機關聯絡人及文件列表
    Action事件，當用戶進到稽稽關通知填寫頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面顯示受稽稽換通知聯絡人及文件列表。
    2. 根據 `audit_session_id`及type為 "audit_session_notification"，查詢list_audit_agency_contact_by_audit_session_id。
    3. 根據 `audit_session_id`，查詢get_audit_session_documents_by_audit_session_id。
    4. 回傳包含 受稽機關聯絡人(audit_session_agencies)以及受稽機關的文件(audit_session_documents)。
    Args:
        req (HasuraGetAuditSessionNotificationsDetailPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditSessionNotificationDetailDataResponse: 包含audit_session_id、audit_session_agencies及audit_session_documents資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取受稽機關通知失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到相關的受稽機關通知，將返回 404 狀態碼。
    """
    try:
        audit_session_id = str(req.input.audit_session_id)

        page_data = await get_audit_session_notification_detail_page_service(
            audit_session_id=audit_session_id
        )
        if not page_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到相關的受稽機關通知資料",
            )
        return GetAuditSessionNotificationDetailDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取受稽機關通知資料成功",
            timestamp=datetime.now(timezone.utc),
            data=page_data,
        )
    except HTTPException as http_exc:
        logger.warning(f"查詢失敗: {http_exc.detail}")
        return GetAuditSessionNotificationDetailDataResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.error(f"處理受稽機關通知資料時發生錯誤: {e}")
        return GetAuditSessionNotificationDetailDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="處理受稽機關通知資料資料失敗",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/detail/document/filling",
    name="audit session notifications:get audit session notification document detail page data",
    response_model=GetAuditSessionNotificationDocumentDetailDataResponse,
    status_code=status.HTTP_200_OK,
)
async def get_audit_session_notification_document_detail_page_data(
    req: HasuraGetAuditSessionNotificationDocumentDetailPageReq,
    _: dict = Depends(verify_hasura_token),
) -> GetAuditSessionNotificationDocumentDetailDataResponse:
    """
    獲取該受稽通知文件，填寫資料
    Action事件，當用戶進到受稽稽關通知 > 文件填寫頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面顯示該受稽稽換通知文件的相關資料。
    2. 根據`audit_session_document_id`查詢`get_audit_session_document_file_type_by_id`。
    3. 若file_type為checklist_management，根據 `audit_session_document_id`查詢`get_audit_checklist_document_detail_by_id。
    3. 若file_type為audit_authority_survey_status，根據 `audit_session_document_id`查詢`get_audit_authority_survey_status_by_audit_session_document_id。
    4. 回傳包含 受稽機關填寫查檢表及調查表相關(audit_session_documents、checklist、audit_authority_survey_status)的資料。
    Args:
        req (HasuraGetAuditSessionNotificationDocumentDetailPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        GetAuditSessionNotificationDocumentDetailDataResponse: 包含audit_session_document_id、file_type、checklist及audit_authority_survey_status資料。
    Raises:
        HTTPException: 如果處理過程中發生獲取受稽機關通知查檢表失敗，將返回 500 狀態碼。
        HTTPException: 如果找不到相關的受稽機關通知查檢表，將返回 404 狀態碼。
    """
    try:
        audit_session_document_id = str(req.input.audit_session_document_id)

        page_data = await get_audit_session_notification_document_detail_page_service(
            audit_session_document_id=audit_session_document_id
        )
        if not page_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到相關的受稽機關通知文件資料",
            )
        return GetAuditSessionNotificationDocumentDetailDataResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="獲取受稽機關通知文件資料成功",
            timestamp=datetime.now(timezone.utc),
            data=page_data,
        )
    except HTTPException as http_exc:
        logger.warning(f"查詢失敗: {http_exc.detail}")
        return GetAuditSessionNotificationDocumentDetailDataResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.error(f"處理受稽機關通知資料時發生錯誤: {e}")
        return GetAuditSessionNotificationDocumentDetailDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="處理受稽機關通知資料資料失敗",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/detail/document/submit",
    name="audit session notifications:get audit session notification document detail page data",
    response_model=UpsertAuditSessionNotificationDocumentEntriesDataResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upsert_audit_session_notification_document_detail_page_data(
    req: HasuraUpsertAuditSessionNotificationDocumentEntriesReq,
    _: dict = Depends(verify_hasura_token),
) -> UpsertAuditSessionNotificationDocumentEntriesDataResponse:
    """獲取該受稽通知文件，填寫資料
    Action事件，當用戶進到受稽稽關通知 > 文件填寫頁面，前端打Webhook給Hasura拿取頁面資料。
    1. 該頁面顯示該受稽稽換通知文件的相關資料。
    2. 根據 `audit_session_document_id`get_audit_checklist_document_detail_by_id。
    4. 回傳包含 是否儲存以及更新成功與否。
    Args:
        req (UpsertAuditSessionNotificationDocumentDetailPageReq): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        UpsertAuditSessionNotificationDocumentEntriesDataResponse: 包含upsert_entries_status更新狀態及is_completed(是否送出)。
    Raises:
        HTTPException: 如果處理過程中發生獲取受稽機關通知查檢表失敗，將返回 500 狀態碼。
    """
    try:
        is_completed = str(req.input.is_completed)
        upsert_entries = req.input.upsert_entries
        audit_session_document_id = str(req.input.audit_session_document_id)
        user_id = str(req.input.user_id)

        page_data = (
            await upsert_audit_session_notification_document_detail_page_service(
                is_completed=is_completed,
                audit_session_document_id=audit_session_document_id,
                upsert_entries=upsert_entries,
                user_id=user_id,
            )
        )
        return UpsertAuditSessionNotificationDocumentEntriesDataResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg="更新受稽機關通知文件資料成功",
            timestamp=datetime.now(timezone.utc),
            data={
                "is_completed": is_completed,
                "upsert_entries_status": page_data.get("upsert_entries_status"),
            },
        )
    except HTTPException as http_exc:
        logger.warning(f"更新失敗: {http_exc.detail}")
        return UpsertAuditSessionNotificationDocumentEntriesDataResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.error(f"處理受稽機關通知資料時發生錯誤: {e}")
        return UpsertAuditSessionNotificationDocumentEntriesDataResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="處理受稽機關通知資料資料失敗",
            timestamp=datetime.now(timezone.utc),
        )


@router.get(
    "/checklist/export/{audit_session_document_id}",
    name="audit session notifications:export checklist to excel",
    status_code=status.HTTP_200_OK,
)
async def export_checklist_to_excel(
    audit_session_document_id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出查檢表到 Excel 檔案"""
    # 取得使用者身份
    await check_user_perm(
        ["audit-session-notification-all-all"],
        credentials,
    )
    try:
        # 取得 checklist entries 資料
        async with get_gql_client() as client:
            result = await client.execute(
                "app/audit_session_notifications/gql/get_checklist_entries_for_export.gql",
                {"audit_session_document_id": str(audit_session_document_id)},
            )

        checklist_entries = result.get("checklist_entry", [])

        if not checklist_entries:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到相關的查檢表資料",
            )

        # 準備 Excel 資料，按照新格式要求
        excel_data = []
        for entry in checklist_entries:
            # 轉換 checklist_result 數值為文字
            result_text = ""
            if entry["checklist_result"] == 0:
                result_text = "符合"
            elif entry["checklist_result"] == 1:
                result_text = "部分符合"
            elif entry["checklist_result"] == 2:
                result_text = "不符合"
            elif entry["checklist_result"] == 3:
                result_text = "不適用"

            excel_data.append(
                {
                    "ID": entry["id"],
                    "書審項目\n大類": entry["checklist_item"]["checklist_topic"][
                        "title"
                    ],
                    "書審項目\n小類": entry["checklist_item"]["content"],
                    "簡述符合、部分符合、不符合或不適用": result_text,
                    "原因說明": entry["checklist_reason"] or "",
                    "紀錄文件": entry["checklist_record"] or "",
                }
            )

        # 建立 DataFrame
        df = pd.DataFrame(excel_data)

        # 將 DataFrame 寫入 Excel
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="查檢表", index=False, startrow=1)

            worksheet = writer.sheets["查檢表"]

            # 設定邊框樣式
            thin_border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin"),
            )

            # 設定標題樣式
            header_fill = PatternFill(
                start_color="E0E0E0", end_color="E0E0E0", fill_type="solid"
            )
            header_font = Font(bold=True)
            center_alignment = Alignment(
                horizontal="center", vertical="center", wrap_text=True
            )

            # 第一層標題：合併儲存格
            worksheet.merge_cells("A1:A2")  # ID
            worksheet["A1"] = "ID"
            worksheet.merge_cells("B1:C1")  # 書審項目
            worksheet["B1"] = "書審項目"
            worksheet.merge_cells("D1:D2")  # 簡述符合、部分符合、不符合或不適用
            worksheet["D1"] = "簡述符合、部分符\n合、不符合或不適用"
            worksheet.merge_cells("E1:E2")  # 原因說明
            worksheet["E1"] = "原因說明"
            worksheet.merge_cells("F1:F2")  # 紀錄文件
            worksheet["F1"] = "紀錄文件"

            # 第二層標題
            worksheet["B2"] = "大類"
            worksheet["C2"] = "小類"

            # 設定標題樣式
            for row in range(1, 3):
                for col in range(1, 7):
                    cell = worksheet.cell(row=row, column=col)
                    cell.alignment = center_alignment
                    cell.border = thin_border
                    cell.fill = header_fill
                    cell.font = header_font

            # 處理資料行，並合併相同大類的儲存格
            current_row = 3
            previous_category = None
            merge_start_row = current_row

            for idx, row_data in df.iterrows():
                current_category = row_data["書審項目\n大類"]

                # 寫入資料
                worksheet.cell(row=current_row, column=1, value=row_data["ID"])
                worksheet.cell(row=current_row, column=2, value=current_category)
                worksheet.cell(
                    row=current_row, column=3, value=row_data["書審項目\n小類"]
                )
                worksheet.cell(
                    row=current_row,
                    column=4,
                    value=row_data["簡述符合、部分符合、不符合或不適用"],
                )
                worksheet.cell(row=current_row, column=5, value=row_data["原因說明"])
                worksheet.cell(row=current_row, column=6, value=row_data["紀錄文件"])

                # 設定資料行的邊框和對齊
                for col in range(1, 7):
                    cell = worksheet.cell(row=current_row, column=col)
                    cell.border = thin_border
                    if col in [1, 2, 4]:  # ID、大類、簡述符合欄位置中
                        cell.alignment = Alignment(
                            horizontal="center", vertical="center", wrap_text=True
                        )
                    else:
                        cell.alignment = Alignment(
                            horizontal="left", vertical="center", wrap_text=True
                        )

                # 檢查是否需要合併大類儲存格
                if idx == len(df) - 1:  # 最後一行
                    if (
                        previous_category == current_category
                        and merge_start_row < current_row
                    ):
                        worksheet.merge_cells(f"B{merge_start_row}:B{current_row}")
                elif idx < len(df) - 1:
                    next_category = df.iloc[idx + 1]["書審項目\n大類"]
                    if current_category != next_category:
                        if (
                            previous_category == current_category
                            and merge_start_row < current_row
                        ):
                            worksheet.merge_cells(f"B{merge_start_row}:B{current_row}")
                        merge_start_row = current_row + 1

                previous_category = current_category
                current_row += 1

            # 調整欄寬
            column_widths = {
                "A": 40,  # ID
                "B": 20,  # 大類
                "C": 40,  # 小類
                "D": 15,  # 簡述符合
                "E": 30,  # 原因說明
                "F": 30,  # 紀錄文件
            }

            for col_letter, width in column_widths.items():
                worksheet.column_dimensions[col_letter].width = width

            # 設定列高
            for row in range(1, current_row):
                worksheet.row_dimensions[row].height = 30

        output.seek(0)

        # 設定檔案名稱
        filename = f"checklist_{audit_session_document_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        headers = {
            "Content-Disposition": f"attachment; filename*=utf-8''{quote(filename)}"
        }

        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers=headers,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"匯出查檢表時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="匯出查檢表失敗",
        )


@router.post(
    "/checklist/import/{audit_session_document_id}",
    name="audit session notifications:import checklist from excel",
    status_code=status.HTTP_200_OK,
)
async def import_checklist_from_excel(
    audit_session_document_id: UUID,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    # 取得使用者身份
    await check_user_perm(
        ["audit-session-notification-all-all"],
        credentials,
    )
    """從 Excel 檔案匯入並更新查檢表"""
    try:
        # 驗證檔案類型
        if not file.filename.endswith((".xlsx", ".xls")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="請上傳 Excel 檔案 (.xlsx 或 .xls)",
            )

        # 讀取 Excel 檔案，處理合併儲存格
        contents = await file.read()

        wb = load_workbook(BytesIO(contents))
        ws = wb.active

        # 記錄合併儲存格的範圍和值
        merged_cells_data = {}
        for merged_range in ws.merged_cells.ranges:
            min_col, min_row, max_col, max_row = merged_range.bounds
            # 取得合併儲存格左上角的值
            top_left_value = ws.cell(row=min_row, column=min_col).value
            # 記錄合併範圍內每個儲存格應該的值
            for row in range(min_row, max_row + 1):
                for col in range(min_col, max_col + 1):
                    merged_cells_data[(row, col)] = top_left_value

        # 讀取資料，處理合併儲存格
        data = []
        for row_idx, row in enumerate(
            ws.iter_rows(min_row=3, values_only=False), start=3
        ):  # 從第3行開始
            # 檢查是否為完全空白行（至少要有大類或小類資料才處理）
            row_data = []
            for col_idx, cell in enumerate(row[:6], start=1):  # 只取前6欄
                # 檢查是否為合併儲存格
                if (row_idx, col_idx) in merged_cells_data:
                    row_data.append(merged_cells_data[(row_idx, col_idx)])
                else:
                    row_data.append(cell.value)

            # 只要大類或小類有資料就處理（不需要一定要有 ID）
            if (
                row_data[1] is not None or row_data[2] is not None
            ):  # 大類(索引1)或小類(索引2)有值
                data.append(row_data)

        # 建立 DataFrame
        df = pd.DataFrame(
            data,
            columns=[
                "ID",
                "大類",
                "小類",
                "簡述符合、部分符合、不符合或不適用",
                "原因說明",
                "紀錄文件",
            ],
        )

        # 處理大類欄位（確保沒有空值）
        if df["大類"].isnull().any():
            df["大類"] = df["大類"].ffill()

        # 準備更新資料
        update_entries = []
        insert_entries = []

        # 轉換結果文字為數值
        result_mapping = {
            "符合": 0,
            "部分符合": 1,
            "不符合": 2,
            "不適用": 3,
        }

        # 初始化結果統計
        results = {
            "updated": 0,
            "inserted": 0,
            "errors": [],
        }

        for idx, row in df.iterrows():
            # 處理 NaN 值和空字串
            entry_id = (
                row["ID"]
                if pd.notna(row["ID"]) and str(row["ID"]).strip() != ""
                else None
            )
            topic_title = row["大類"] if pd.notna(row["大類"]) else ""
            item_content = row["小類"] if pd.notna(row["小類"]) else ""
            checklist_result = result_mapping.get(
                str(row["簡述符合、部分符合、不符合或不適用"]).strip(), None
            )
            checklist_reason = row["原因說明"] if pd.notna(row["原因說明"]) else None
            checklist_record = row["紀錄文件"] if pd.notna(row["紀錄文件"]) else None

            # 跳過沒有大類或小類的行
            if not topic_title or not item_content:
                continue

            if entry_id:
                # 如果有 ID，準備更新資料
                try:
                    # 驗證 ID 格式
                    ValidateUUID(id=entry_id)
                except Exception:
                    results["errors"].append(
                        f"第 {idx + 3} 行：ID格式不符合UUID: {str(e)}"
                    )
                    continue
                entry_data = {
                    "id": str(entry_id),
                    "checklist_result": checklist_result,
                    "checklist_reason": checklist_reason,
                    "checklist_record": checklist_record,
                }
                update_entries.append(entry_data)
            else:
                # 如果沒有 ID，需要根據大類小類找到對應的 checklist_item_id 並新增
                try:
                    # 查詢對應的 checklist_item_id
                    async with get_gql_client() as client:
                        item_result = await client.execute(
                            "app/audit_session_notifications/gql/get_checklist_item_by_content.gql",
                            {"topic_title": topic_title, "item_content": item_content},
                        )

                    checklist_items = item_result.get("checklist_item", [])
                    if checklist_items:
                        checklist_item_id = checklist_items[0]["id"]
                        entry_data = {
                            "audit_session_document_id": str(audit_session_document_id),
                            "checklist_item_id": str(checklist_item_id),
                            "checklist_result": checklist_result,
                            "checklist_reason": checklist_reason,
                            "checklist_record": checklist_record,
                        }
                        insert_entries.append(entry_data)
                    else:
                        results["errors"].append(
                            f"第 {idx + 3} 行：找不到對應的查檢項目 (大類: {topic_title}, 小類: {item_content})"
                        )
                except Exception as e:
                    results["errors"].append(
                        f"第 {idx + 3} 行：查詢查檢項目時發生錯誤: {str(e)}"
                    )

        # 執行更新和新增

        # 更新現有記錄
        if update_entries:
            async with get_gql_client() as client:
                for entry in update_entries:
                    try:
                        update_result = await client.execute(
                            "app/audit_session_notifications/gql/update_checklist_entry_by_pk.gql",
                            entry,
                        )
                        if update_result.get("update_checklist_entry_by_pk"):
                            results["updated"] += 1
                    except Exception as e:
                        results["errors"].append(
                            f"更新 ID {entry['id']} 時發生錯誤: {str(e)}"
                        )

        # 新增新記錄
        if insert_entries:
            async with get_gql_client() as client:
                insert_result = await client.execute(
                    "app/audit_session_notifications/gql/upsert_audit_checklist_document_detail.gql",
                    {"objects": insert_entries},
                )
                if insert_result.get("insert_checklist_entry"):
                    results["inserted"] = insert_result["insert_checklist_entry"][
                        "affected_rows"
                    ]

        return {
            "message": "匯入完成",
            "updated_count": results["updated"],
            "inserted_count": results["inserted"],
            "errors": results["errors"],
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"匯入查檢表時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"匯入查檢表失敗: {str(e)}",
        )


@router.post(
    "/audit_authority_survey_status/import/{audit_session_document_id}",
    name="audit session notifications:import audit_authority_survey_status from excel",
    status_code=status.HTTP_200_OK,
)
async def import_audit_authority_survey_status_from_excel(
    audit_session_document_id: UUID,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    # 取得使用者身份
    user = await check_user_perm(
        ["audit-session-notification-all-all"],
        credentials,
    )
    """從 Excel 檔案匯入並更新受稽機關現況調查表"""
    try:
        contents = await file.read()
        result = await validate_and_import_audit_authority_survey_status_from_excel(
            audit_session_document_id, contents, user
        )

        if result["error_rows"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AuditAuthoritySurveyStatusImportResult(
                    imported_count=result["imported_count"],
                    total_rows=result["total_rows"],
                    error_rows=result["error_rows"],
                ).model_dump(),
            )

        return AuditAuthoritySurveyStatusImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("匯入受稽機關現況調查表資料失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"匯入失敗: {str(e)}",
        )


@router.get(
    "/audit_authority_survey_status/export",
    name="audit session notifications:export audit_authority_survey_status from excel",
    status_code=status.HTTP_200_OK,
)
async def export_audit_authority_survey_status(
    audit_session_document_id: UUID = Form(...),
    audit_session_id: UUID = Form(...),
    file_type: FileType = FileType.xlsx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    # 取得使用者身份
    await check_user_perm(
        ["audit-session-notification-all-all"],
        credentials,
    )
    """匯出受稽機關現況調查表到 Excel 檔案"""
    try:
        file_buffer = await export_audit_authority_survey_status_file(
            audit_session_id, audit_session_document_id
        )

        # 產生檔案名稱
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"受稽機關現況調查表_{timestamp}{file_type.value}"
        encoded_filename = quote(filename)

        # 取得對應的媒體類型
        media_type = get_media_type_for_file_type(file_type)

        headers = {
            "Content-Disposition": f"attachment; filename={encoded_filename}",
            "Content-Type": media_type,
        }

        return StreamingResponse(
            iter([file_buffer.getvalue()]),
            media_type=media_type,
            headers=headers,
        )

    except Exception as e:
        logger.exception("匯出受稽機關現況調查表失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"匯出失敗: {str(e)}",
        )
