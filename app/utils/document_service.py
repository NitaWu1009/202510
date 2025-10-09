import logging
from io import BytesIO
from pathlib import Path
from uuid import UUID

from app.core.config import PRE_AUDIT_NOTIFICATION_DIR
from app.helper.generate.file import (
    convert_docx_to_pdf_odt_with_specific_output_path,
    generate_word_with_table,
)
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_dt_now_with_tz
from app.utils.user_service import (
    get_audit_session_other_worker_by_audit_session_other_worker_id_audit_session_id,
    get_next_committee_by_next_committee_id_audit_session_id_and_type,
    get_next_observer_by_next_observer_id_and_audit_session_id,
)

from .schema import (
    AuditSessionDocumentData,
    DocumentDimensionData,
    DocumentIdData,
    DocumentTypeData,
    OnsiteAuditDocumentEntries,
    UserRole,
)

logger = logging.getLogger(__name__)


async def get_checklist_document_id_by_type(type: str, year: int) -> DocumentIdData:
    """利用類型查詢查檢表(checklist)id
    Args:
        type (str): 文件類型。 ex: 公務機關、特定非公務機關及工控
        year (int): 西元年度。
    Returns:
        dict:{
            checklst_id(str):
        }
    """
    try:
        id = None
        async with get_gql_client() as c:
            check_resp = await c.execute(
                "app/utils/gql/get_checklist_by_year.gql",
                {
                    "year": year,
                    "phrases_name": type,
                    "code": "checklist_category",
                },
            )
        checklist_docs = check_resp.get("checklist")

        if checklist_docs:
            id = checklist_docs[0].get("id")
        return {"document_id": id}
    except Exception as e:
        logger.error(f"Error getting checklist id by document type: {e}")


async def get_checklist_type_by_id(id: UUID) -> DocumentTypeData:
    """利用公版id查詢查檢表(checklist)類型
    Args:
        id (uuid): 查檢表公版文件id。
    Returns:
        dict:{
            document_type(str): 查檢表文件類型。 ex: 公務機關、特定非公務機關及工控
            document_type_id(uuid): 查檢表類型id。
        }
    """
    try:
        document_type = None
        async with get_gql_client() as c:
            check_resp = await c.execute(
                "app/utils/gql/get_checklist_by_id.gql",
                {
                    "id": id,
                },
            )
        checklist_docs = check_resp.get("checklist")

        if checklist_docs:
            document_type_id = checklist_docs[0].get("phrase").get("id")
            document_type = checklist_docs[0].get("phrase").get("name")
        return {"document_type": document_type, "document_type_id": document_type_id}
    except Exception as e:
        logger.error(f"Error getting checklist document type by id: {e}")


async def get_audit_session_document_file_type_id_by_id(
    id: UUID,
) -> UUID:
    """利用id查詢檔案類型id(file_type_id)
    Args:
        id (uuid): 受稽機關通知文件id。
    Returns:
        file_type_id(uuid): 受稽機關通知文件類型id。
    """
    try:
        file_type_id = None
        async with get_gql_client() as c:
            audit_session_documents_resp = await c.execute(
                "app/utils/gql/get_audit_session_document_file_type_id_by_id.gql",
                {
                    "id": id,
                },
            )

        audit_session_documents = audit_session_documents_resp.get(
            "audit_session_documents"
        )
        if audit_session_documents:
            file_type_id = audit_session_documents[0].get("file_type_id")

        return file_type_id
    except Exception as e:
        logger.error(f"Error getting audit session document file_type_id by id: {e}")


async def get_checklist_topic_dimension_by_checklist_item_id(
    checklist_item_id: UUID,
) -> DocumentDimensionData:
    """利用checklist_item_id查詢查檢表(checklist)
    Args:
        checklist_item_id (uuid): 查檢表小項id。
    Returns:
        dict:{
            dimension_name: 文件類型名稱
            dimension_id: 文件類型id
        }
    """
    try:
        async with get_gql_client() as c:
            checklist_topic_resp = await c.execute(
                "app/utils/gql/get_checklist_topic_dimension_by_checklist_item_id.gql",
                {
                    "checklist_item_id": checklist_item_id,
                },
            )

        dimension_name = (
            checklist_topic_resp.get("checklist_topic")[0].get("phrase").get("name")
        )
        dimension_id = (
            checklist_topic_resp.get("checklist_topic")[0].get("phrase").get("id")
        )
        return {"dimension_name": dimension_name, "dimension_id": dimension_id}
    except Exception as e:
        logger.error(
            f"Error getting checklist topic dimension by checklist item id: {e}"
        )


async def get_onsite_audit_score_document_id_by_type(
    type: str, year: int
) -> DocumentIdData:
    """利用類型查詢稽核發現表(onsite_audit_score)id
    Args:
        type (str): 文件類型。 ex: 工控及一般(策略、管理、技術)
        year (int): 西元年度。
    Returns:
        dict:{
            onsite_audit_score_id(str):
        }
    """
    try:
        id = None
        async with get_gql_client() as c:
            onsite_audit_score_resp = await c.execute(
                "app/utils/gql/get_onsite_audit_score_by_year.gql",
                {
                    "year": year,
                    "phrases_name": type,
                    "code": "audit_score_category",
                },
            )
        onsite_audit_score_docs = onsite_audit_score_resp.get(
            "onsite_audit_score_sheet"
        )
        if onsite_audit_score_docs:
            id = onsite_audit_score_docs[0].get("id")

        return {"document_id": id}
    except Exception as e:
        logger.error(f"Error getting onsite audit score id by document type: {e}")


async def get_onsite_audit_document_by_audit_session_id(
    audit_session_id: UUID,
) -> OnsiteAuditDocumentEntries:
    """利用稽核場次id查詢現場稽核文件(onsite_audit_document)清單
    Args:
        audit_session_id (UUID): 稽核場次id。
    Returns:
        onsite_audit_document_docs(list): 稽核發現文件。
    """
    try:
        async with get_gql_client() as c:
            onsite_audit_document_resp = await c.execute(
                "app/utils/gql/get_committee_onsite_audit_document_by_audit_session_id.gql",
                {"audit_session_id": audit_session_id},
            )
        onsite_audit_document_docs = onsite_audit_document_resp.get(
            "onsite_audit_document_entry"
        )

        return onsite_audit_document_docs
    except Exception as e:
        logger.error(f"Error getting onsite audit document id by audit session id: {e}")


async def get_audit_checklist_document_detail_by_audit_session_id(
    audit_session_document_id: UUID,
) -> AuditSessionDocumentData:
    """取得資通安全稽核實地稽核表、查檢表"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_audit_checklist_document_detail_by_id.gql",
                {"audit_session_document_id": audit_session_document_id},
            )

            audit_session_document = resp.get("audit_session_documents", [{}])[0]

        return audit_session_document
    except Exception as e:
        logger.error(f"Error getting participants by audit session id: {e}")
        return {}


async def get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type(
    audit_session_id: UUID,
    dimension_id: UUID,
    file_type: str = "checklist_management",
) -> AuditSessionDocumentData:
    """取得該場次的受稽機關通知填寫文件id"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_audit_session_document_by_audit_session_id_and_dimension_id_and_file_type.gql",
                {
                    "audit_session_id": audit_session_id,
                    "dimension_id": dimension_id,
                    "file_type": file_type,
                },
            )

            audit_session_document = resp.get("audit_session_documents", [{}])[0].get(
                "id"
            )

        return audit_session_document
    except Exception as e:
        logger.error(
            f"Error getting audit_session_document id by audit session id and dimension_id and file_type: {e}"
        )
        return {}


async def generate_checklist_file(
    audit_session_id: UUID,
    data: dict,
    file_name: str,
    title: str,
) -> None:
    """
    產生查檢表檔案.

    Args:
        data: List of committee data dictionaries
        file_type: Type of file to generate (xlsx, csv, pdf, docx, odt, ods)
        username: Username for watermark (only used for PDF)

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
        "書審項目",
        "書審項目內容",
        "是否符合",
        "說明理由",
        "紀錄文件",
    ]
    result_mapping = {0: "符合", 1: "部分符合", 2: "不符合", 3: "不適用"}

    checklist_topics = data.get("checklist_topics", [])

    # 處理資料並轉換為適合 generate_file_with_table 的格式
    table_data = []
    for topic in checklist_topics:
        # 處理書審項目
        topic_title = topic.get("title", "")
        checklist_items = topic.get("checklist_items", [])
        for item in checklist_items:
            # 處理書審項目內容
            content = item.get("content", "")
            checklist_entries = item.get("checklist_entries", [])

            for entry in checklist_entries:
                # 是否符合
                checklist_result = result_mapping.get(
                    entry.get("checklist_result"), "不符合"
                )
                # 說明理由
                checklist_reason = entry.get("checklist_reason", "")
                # 紀錄文件
                checklist_record = entry.get("checklist_record", "")

                row = [
                    topic_title,
                    content,
                    checklist_result,
                    checklist_reason,
                    checklist_record,
                ]

                table_data.append(row)

    # 產生檔案
    docx_byte_file = generate_word_with_table(
        title=title, table_titles=table_titles, table_data=table_data
    )

    output_path = f"{PRE_AUDIT_NOTIFICATION_DIR}/{audit_session_id}/{file_name}.pdf"
    result = convert_docx_to_pdf_odt_with_specific_output_path(
        docx_byte_file,
        Path(output_path),
    )
    logger.info(f"受稽機關文件 {output_path}: {result} 已處理完成")


async def generate_audit_authority_survey_status_file(
    audit_session_id: UUID,
    data: dict,
    file_name: str,
) -> None:
    """
    產生查檢表檔案.

    Args:
        data: List of committee data dictionaries

    Returns:
        BytesIO: File content as byte stream
    """
    # 設定表頭
    table_titles = [
        "受稽機關",
        "辦公地點",
        "辦公單位",
        "使用者電腦數量",
        "核心資通系統名稱",
        "系統管理員存取核心資通系統地點",
        "網域主機地點",
        "網域主機管理者存取網域主機地點",
    ]

    # 處理資料並轉換為適合 generate_file_with_table 的格式
    table_data = [
        [
            item.get("authority_name", ""),
            item.get("location", ""),
            item.get("department", ""),
            item.get("computer_numbers", 0),
            item.get("core_system_name", ""),
            item.get("admin_access_core_system_location", ""),
            item.get("domain_server_location", ""),
            item.get("admin_domain_server_access_location", ""),
        ]
        for item in data
    ]

    # 產生檔案
    docx_byte_file = generate_word_with_table(
        title=file_name, table_titles=table_titles, table_data=table_data
    )

    output_path = f"{PRE_AUDIT_NOTIFICATION_DIR}/{audit_session_id}/{file_name}.pdf"
    result = convert_docx_to_pdf_odt_with_specific_output_path(
        docx_byte_file,
        Path(output_path),
    )
    logger.info(f"受稽機關文件 {output_path}: {result} 已處理完成")


async def get_participants_by_audit_session_id(
    audit_session_id: UUID,
) -> dict:
    """取得參與者資料"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_participants_by_audit_session_id.gql",
                {"audit_session_id": audit_session_id},
            )
            audit_session = resp.get("audit_sessions", [])[0]
            next_committees = [
                {
                    "id": i.get("next_committee").get("id"),
                    "name": i.get("next_committee").get("name"),
                    "email": i.get("next_committee").get("email"),
                    "dimension_name": i.get("next_committee")
                    .get("dimension", "")
                    .get("name", ""),
                }
                for i in audit_session.get("audit_session_next_committees", [])
            ]
            next_observers = [
                i.get("next_observer")
                for i in audit_session.get("audit_session_next_observers", [])
            ]
            next_observations = [
                i.get("next_observation")
                for i in audit_session.get("audit_session_next_observations", [])
            ]
            return {
                "next_committees": next_committees,
                "next_observers": next_observers,
                "next_observations": next_observations,
            }
    except Exception as e:
        logger.error(f"Error getting participants by audit session id: {e}")
        return {}


async def generate_pre_audit_files_by_audit_session_id_audit_session_document_id_file_type_and_dimension_name(
    audit_session_id: UUID,
    audit_session_document_id: UUID,
    file_type: str,
    dimension_name: str,
) -> None:
    """ """
    try:
        result = await get_audit_checklist_document_detail_by_audit_session_id(
            audit_session_document_id
        )

        if file_type == "checklist_management":
            if not result.get("checklist_documents"):
                logger.error(
                    f"查無查檢表資料，無法產生查檢表檔案: {audit_session_document_id}"
                )
                return
            # 產生查檢表檔案
            await generate_checklist_file(
                audit_session_id=audit_session_id,
                data=result.get("checklist_documents"),
                file_name=f"資通安全稽核實地稽核表-{dimension_name}",
                title="資通安全稽核實地稽核表",
            )
        elif file_type == "audit_authority_survey_status":
            if not result.get("audit_authority_survey_statuses"):
                logger.error(
                    f"查無受稽機關現況調查表資料，無法產生受稽機關現況調查表檔案: {audit_session_document_id}"
                )
                return
            # 產生受稽機關現況調查表檔案
            await generate_audit_authority_survey_status_file(
                audit_session_id=audit_session_id,
                data=result.get("audit_authority_survey_statuses"),
                file_name=f"受稽機關現況調查表",
            )
        else:
            logger.error(f"Unsupported file type: {file_type}")
            return None

    except (ValueError, KeyError, TypeError) as e:
        logger.error(f"處理受稽機關文件輸出資料格式錯誤: {e}")
    except Exception as e:
        logger.error(f"處理受稽機關文件時發生錯誤: {e}")


def read_pdf_and_add_watermark_bytesio(dir_path: Path, username: str) -> BytesIO:
    # read output file
    with open(dir_path, "rb") as f:
        converted_bytes = BytesIO(f.read())
    converted_bytes.seek(0)

    now = get_dt_now_with_tz()
    temp_pdf = add_watermark_to_pdf(
        converted_bytes, f"{username} {now.strftime('%Y-%m-%d %H:%M')}"
    )

    return temp_pdf


async def generate_attachment_bytes_io_by_user_id_audit_session_id_type_and_page(
    user_id: UUID, audit_session_id: UUID, type: str, page: str
) -> list[tuple[BytesIO, str]]:
    """
    根據 user_id, audit_session_id, type, page 讀取對應的檔案
    並在檔案上面＋上浮水印後回傳

    Return
    list[tuplbe[BytesIO, str]]
        BytesIO: 經過處理過的 pdf BytesIO
        str: 附件的檔名
    """
    attachment_bytes_io = []
    username = ""
    dimension_name = None
    if type == UserRole.next_observer:
        next_observer = (
            await get_next_observer_by_next_observer_id_and_audit_session_id(
                next_observer_id=user_id, audit_session_id=audit_session_id
            )
        )
        username = next_observer.get("name")
    elif type == UserRole.next_committee:
        next_committee = (
            await get_next_committee_by_next_committee_id_audit_session_id_and_type(
                next_committee_id=user_id,
                audit_session_id=audit_session_id,
                type="committee",
            )
        )
        username = next_committee.get("name")
        dimension_name = next_committee.get("dimension_name")
    elif type == UserRole.next_committee_visitor:
        next_committee_visitor = (
            await get_next_committee_by_next_committee_id_audit_session_id_and_type(
                next_committee_id=user_id,
                audit_session_id=audit_session_id,
                type="visitor",
            )
        )
        username = next_committee_visitor.get("name")
    elif type == UserRole.audit_session_other_worker:
        audit_session_other_worker = await get_audit_session_other_worker_by_audit_session_other_worker_id_audit_session_id(
            audit_session_other_worker_id=user_id, audit_session_id=audit_session_id
        )
        username = audit_session_other_worker.get("name")

    dir_path = Path(f"{PRE_AUDIT_NOTIFICATION_DIR}/{audit_session_id}")
    dir_path.mkdir(parents=True, exist_ok=True)  # 若資料夾不存在會自動建立

    # 所有檔案
    all_files = [f for f in dir_path.iterdir() if f.is_file()]

    if dimension_name == "工業控制":
        # 工業控制的委員全部寄出
        for file in all_files:
            temp = read_pdf_and_add_watermark_bytesio(
                dir_path=file.resolve(), username=username
            )
            attachment_bytes_io.append((temp, file.name))
    else:
        # 非工業控制的收件者，過濾工控的檔案
        filtered_files = [f for f in all_files if "工控" not in f.name]
        for file in filtered_files:
            temp = read_pdf_and_add_watermark_bytesio(
                dir_path=file.resolve(), username=username
            )
            attachment_bytes_io.append((temp, file.name))

    return attachment_bytes_io


async def get_onsite_audit_document_by_audit_session_id(
    audit_session_id: UUID,
) -> OnsiteAuditDocumentEntries:
    """利用稽核場次id查詢現場稽核文件(onsite_audit_document)清單
    Args:
        audit_session_id (UUID): 稽核場次id。
    Returns:
        onsite_audit_document_docs(list): 稽核發現文件。
    """
    try:
        async with get_gql_client() as c:
            onsite_audit_document_resp = await c.execute(
                "app/utils/gql/get_committee_onsite_audit_document_by_audit_session_id.gql",
                {"audit_session_id": audit_session_id},
            )
        onsite_audit_document_docs = onsite_audit_document_resp.get(
            "onsite_audit_document_entry"
        )

        return onsite_audit_document_docs
    except Exception as e:
        logger.error(f"Error getting onsite audit document id by audit session id: {e}")


async def is_agency_all_filled_audit_session_notification_by_audit_session_id(
    audit_session_id: UUID,
) -> bool:
    """
    判斷該機關是否已完成機關填寫
    audit_session_documents 排除 type 是 cyber_security_status_report的填寫狀態,
    因為 cyber_security_status_report是 資安現況簡報稽催信
    尚未完成則會寄送受稽機關填寫稽催信
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_audit_notify_mail_document_not_fill_statuses_by_audit_session_id.gql",
                {"audit_session_id": audit_session_id},
            )
        # 長度大於 0表示有尚未填寫的文件
        audit_session_documents = resp.get("audit_session_documents")

        # true: 都已填寫, false: 有尚未填寫，需寄信
        return True if len(audit_session_documents) == 0 else False
    except Exception:
        raise


async def is_cyber_security_status_report_uploaded_by_audit_session_id(
    audit_session_id: UUID,
) -> bool:
    """
    判斷該機關是否已完成上傳資安現況簡報相關檔案，如果有上傳
    audit_session_documents type 是 cyber_security_status_report 的填寫狀態會是 true
    否的話則會是 false 並寄出 資安現況簡報稽催信
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_audit_notify_mail_cyber_security_status_report_not_fill_statuses_by_audit_session_id.gql",
                {"audit_session_id": audit_session_id},
            )
        # 長度大於 0表示文件已上傳
        audit_session_documents = resp.get("audit_session_documents")

        # true: 已填寫, false: 尚未填寫，需寄信
        return True if len(audit_session_documents) > 0 else False
    except Exception:
        raise


async def is_editor_filled_audit_session_document_editor_fill_status(
    audit_session_id: UUID, editor_type: str, editor_id: UUID
) -> bool:
    """判斷該用戶是否已完成行前通知填寫"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_editor_filled_audit_session_document_editor_fill_status.gql",
                {
                    "audit_session_id": audit_session_id,
                    "editor_type": editor_type,
                    "editor_id": editor_id,
                },
            )
        # 長度大於 0表示已填寫
        audit_session_document_editor_fill_statuses = resp.get(
            "audit_session_document_editor_fill_status"
        )

        # true: 都已填寫, false: 有尚未填寫，需寄信
        return True if len(audit_session_document_editor_fill_statuses) > 0 else False
    except Exception:
        raise


async def get_editor_pre_notification_fill_status_by_audit_session_id(
    audit_session_id: UUID, page_type: str
) -> dict:
    """獲取剛場次所有用戶的填寫狀態"""
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/utils/gql/get_all_audit_session_document_editor_fill_status.gql",
                {
                    "audit_session_id": audit_session_id,
                    "editor_type": page_type,
                },
            )
        audit_session_document_editor_fill_statuses = resp.get(
            "audit_session_document_editor_fill_status"
        )
        fill_status_dict = {
            item["editor_id"]: item
            for item in audit_session_document_editor_fill_statuses
        }
        return fill_status_dict
    except Exception:
        raise
