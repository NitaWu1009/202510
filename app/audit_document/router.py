from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.doc.resources import return_stream_depends_path, return_zip_file
from app.helper.doc.schema import DownloadDocSchema
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_events
from app.helper.utlis import get_current_year
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .resources import get_audit_docs, import_document, upload_document
from .schemas import DocumentType, ImportDocumentType

router = APIRouter()

security = HTTPBearer()


@router.post(
    "/{year}/{type}/upload",
    name="audit document: upload document",
    response_model=Detail,
)
async def upload_audit_document(
    type: DocumentType,
    year: int,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """上傳稽核文件，僅接受 .pdf 格式"""

    user = await check_user_perm(
        ["audit-doc-management-all-all"],
        credentials,
    )
    if Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="只允許上傳 PDF 檔案")
    await upload_document(type, year, file)

    if type == DocumentType.audit_plan:
        log_code = LogCode.AUDIT_PLAN_ADD
    elif type == DocumentType.audit_summary:
        log_code = LogCode.AUDIT_SUMMARY_ADD
    elif type == DocumentType.committee_privacy_consent:
        log_code = LogCode.AUDIT_COMMITTEE_PRIVACY_CONSENT_UPLOAD
    elif type == DocumentType.committee_nda:
        log_code = LogCode.AUDIT_COMMITTEE_NDA_UPLOAD
    elif type == DocumentType.observer_privacy_consent:
        log_code = LogCode.AUDIT_OBSERVER_PRIVACY_CONSENT_UPLOAD
    elif type == DocumentType.observer_nda:
        log_code = LogCode.AUDIT_OBSERVER_NDA_UPLOAD
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={
            "type": type,
            "year": year,
        },
    )
    return Detail(detail="上傳成功")


@router.post(
    "/{year}/{type}/import",
    name="audit document: import document",
    response_model=Detail,
)
async def import_audit_documents(
    type: ImportDocumentType,
    year: int,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """匯入稽核文件，僅接受 .zip 格式"""

    user = await check_user_perm(
        ["audit-doc-management-all-all"],
        credentials,
    )
    if Path(file.filename).suffix.lower() != ".zip":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="只允許上傳 ZIP 檔案")
    await import_document(type, year, file)
    log_code = LogCode.AUDIT_SUMMARY_IMPORT
    if type == ImportDocumentType.audit_plan:
        log_code = LogCode.AUDIT_PLAN_IMPORT
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={
            "type": type,
            "year": year,
        },
    )
    return Detail(detail="上傳成功")


@router.get(
    "/{year}/{type}/download/multi",
    name="audit document: export document",
)
async def export_audit_documents(
    type: ImportDocumentType,
    year: int,
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出資料檢索"""
    user = await check_user_perm(
        ["audit-doc-management-all-all"],
        credentials,
    )
    audit_docs = await get_audit_docs(type, year)
    response = await return_zip_file(
        [
            DownloadDocSchema(fpath=audit_doc["fpath"], fname=audit_doc["fname"])
            for audit_doc in audit_docs
        ],
        username=user.username,
    )
    log_code = LogCode.AUDIT_SUMMARY_EXPORT
    if type == ImportDocumentType.audit_plan:
        log_code = LogCode.AUDIT_PLAN_EXPORT
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={
            "type": type,
            "year": year,
        },
    )
    return response


@router.get(
    "/{year}/{type}/{id}/download",
    name="audit document: download document",
)
async def download_audit_document(
    type: DocumentType,
    year: int,
    id: UUID,
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> StreamingResponse:
    """下載稽核文件"""
    query = {"id": id, "type": type, "year": year}

    if type == DocumentType.audit_plan:
        log_code = LogCode.AUDIT_PLAN_DOWNLOAD
    elif type == DocumentType.audit_summary:
        log_code = LogCode.AUDIT_SUMMARY_DOWNLOAD
    elif type == DocumentType.committee_privacy_consent:
        log_code = LogCode.AUDIT_COMMITTEE_PRIVACY_CONSENT_DOWNLOAD
    elif type == DocumentType.committee_nda:
        log_code = LogCode.AUDIT_COMMITTEE_NDA_DOWNLOAD
    elif type == DocumentType.observer_privacy_consent:
        log_code = LogCode.AUDIT_OBSERVER_PRIVACY_CONSENT_DOWNLOAD
    elif type == DocumentType.observer_nda:
        log_code = LogCode.AUDIT_OBSERVER_NDA_DOWNLOAD
    user = await check_user_perm(
        ["audit-doc-management-all-all"],
        credentials,
    )
    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit_document/gql/get_uploaded_docs_by_type_year_id.gql", query
        )
        if not results["audit_document_mgmt"]:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=log_code,
                data=query,
                extra_text="File not found.",
            )
            raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")
        audit_documents = results["audit_document_mgmt"][0]["audit_documents"]
    if not audit_documents:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=log_code,
            data=query,
            extra_text="File not found.",
        )
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    response = await return_stream_depends_path(
        audit_documents[0]["fpath"], audit_documents[0]["fname"], user.username
    )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data=query,
    )
    return response


@router.post(
    "/trigger/clone",
    name="audit document: clone document",
)
async def trigger_clone_document(
    _=Depends(auth_hasura_events),
):
    """檢查並為最新的一年自動新增一份一樣的稽核文件管理"""

    current_year = get_current_year()
    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit_document/gql/get_audit_doc_managements.gql",
            {"years": [current_year, current_year + 1]},
        )
    current_mgmt_list, next_current_mgmt_list = [], []
    for audit_doc_mgmt in results["audit_document_mgmt"]:
        if audit_doc_mgmt["year"] == current_year:
            current_mgmt_list.append(audit_doc_mgmt)
        else:
            next_current_mgmt_list.append(audit_doc_mgmt)
    ## 確認是否已存在
    if next_current_mgmt_list:
        return Detail(detail="已同步至最新")
    ## 複製列表
    (
        next_audit_documents,
        next_audit_emails,
        next_checklists,
        next_checklist_topics,
        next_checklist_items,
        next_observer_session_score_weights,
        next_onsite_audit_score_sheets,
        next_onsite_audit_score_items,
        next_technical_inspection_categories,
        next_technical_inspection_items,
    ) = ([], [], [], [], [], [], [], [], [], [])
    for current_mgmt in current_mgmt_list:
        ## 新增稽核文件
        # 更新 id（避免與舊資料重複）
        next_current_mgmt_id = str(uuid4())
        next_current_mgmt_list.append(
            {
                "id": next_current_mgmt_id,
                "code": current_mgmt["code"],
                "name": current_mgmt["name"],
                "year": current_mgmt["year"] + 1,
                "category": current_mgmt["category"],
            }
        )

        ## 根據稽核文件類型複製對應資料
        if current_mgmt["code"] in [
            "audit_plan",
            "audit_summary",
            "committee_privacy_consent",
            "committee_nda",
            "observer_privacy_consent",
            "observer_nda",
        ]:
            for audit_document in current_mgmt["audit_documents"]:
                if audit_document["is_deleted"]:
                    continue
                next_audit_document = audit_document.copy()
                next_audit_document.update(
                    {"type_id": next_current_mgmt_id, "id": str(uuid4())}
                )
                next_audit_documents.append(next_audit_document)
        elif current_mgmt["category"] == "email":
            for audit_email in current_mgmt["audit_emails"]:
                if audit_email["is_deleted"]:
                    continue
                next_audit_email = audit_email.copy()
                next_audit_email.update(
                    {"type_id": next_current_mgmt_id, "id": str(uuid4())}
                )
                next_audit_emails.append(next_audit_email)
        elif current_mgmt["code"] == "checklist_management":
            for checklist in current_mgmt["checklists"]:
                if checklist["is_deleted"]:
                    continue
                next_checklist_id = str(uuid4())
                next_checklists.append(
                    {
                        "category_id": checklist["category_id"],
                        "type_id": next_current_mgmt_id,
                        "id": next_checklist_id,
                        "name": checklist["name"],
                    }
                )

                for checklist_topic in checklist["checklist_topics"]:
                    if checklist_topic["is_deleted"]:
                        continue
                    next_checklist_topic_id = str(uuid4())
                    next_checklist_topics.append(
                        {
                            "order": checklist_topic["order"],
                            "id": next_checklist_topic_id,
                            "checklist_id": next_checklist_id,
                            "title": checklist_topic["title"],
                            "dimension_id": checklist_topic["dimension_id"],
                        }
                    )
                    for checklist_item in checklist_topic["checklist_items"]:
                        if checklist_item["is_deleted"]:
                            continue
                        next_checklist_item_id = str(uuid4())
                        next_checklist_items.append(
                            {
                                "id": next_checklist_item_id,
                                "order": checklist_item["order"],
                                "topic_id": next_checklist_topic_id,
                                "content": checklist_item["content"],
                                "audit_focus": checklist_item["audit_focus"],
                                "audit_basis": checklist_item["audit_basis"],
                                "audit_reference": checklist_item["audit_reference"],
                                "audit_evidence": checklist_item["audit_evidence"],
                                "audit_code": checklist_item["audit_code"],
                            }
                        )

        elif current_mgmt["code"] == "technical_inspection_report":
            for technical_inspection_categorie in current_mgmt[
                "technical_inspection_categories"
            ]:
                if technical_inspection_categorie["is_deleted"]:
                    continue
                next_technical_inspection_categorie_id = str(uuid4())
                next_technical_inspection_categories.append(
                    {
                        "id": next_technical_inspection_categorie_id,
                        "type_id": next_current_mgmt_id,
                        "name": technical_inspection_categorie["name"],
                        "allocation": technical_inspection_categorie["allocation"],
                        "order": technical_inspection_categorie["order"],
                    }
                )
                for technical_inspection_item in technical_inspection_categorie[
                    "technical_inspection_items"
                ]:
                    if technical_inspection_item["is_deleted"]:
                        continue
                    next_technical_inspection_item_id = str(uuid4())
                    next_technical_inspection_items.append(
                        {
                            "id": next_technical_inspection_item_id,
                            "category_id": next_technical_inspection_categorie_id,
                            "name": technical_inspection_item["name"],
                            "order": technical_inspection_item["order"],
                        }
                    )
        elif current_mgmt["code"] == "onsite_audit_score_sheet":
            for onsite_audit_score_sheet in current_mgmt["onsite_audit_score_sheets"]:
                if onsite_audit_score_sheet["is_deleted"]:
                    continue
                next_onsite_audit_score_sheet_id = str(uuid4())
                next_onsite_audit_score_sheets.append(
                    {
                        "name": onsite_audit_score_sheet["name"],
                        "category_id": onsite_audit_score_sheet["category_id"],
                        "id": next_onsite_audit_score_sheet_id,
                        "type_id": next_current_mgmt_id,
                        "note": onsite_audit_score_sheet["note"],
                    }
                )
                for onsite_audit_score_item in onsite_audit_score_sheet[
                    "onsite_audit_score_items"
                ]:
                    if onsite_audit_score_item["is_deleted"]:
                        continue
                    next_onsite_audit_score_item_id = str(uuid4())
                    next_onsite_audit_score_items.append(
                        {
                            "id": next_onsite_audit_score_item_id,
                            "sheet_id": next_onsite_audit_score_sheet_id,
                            "content": onsite_audit_score_item["content"],
                            "dimension_id": onsite_audit_score_item["dimension_id"],
                            "max_score": onsite_audit_score_item["max_score"],
                        }
                    )
        elif current_mgmt["code"] == "observer_session_score_weight":
            for observer_session_score_weight in current_mgmt[
                "observer_session_score_weights"
            ]:
                if observer_session_score_weight["is_deleted"]:
                    continue
                next_observer_session_score_weight_id = str(uuid4())
                next_observer_session_score_weights.append(
                    {
                        "objective_weight": observer_session_score_weight[
                            "objective_weight"
                        ],
                        "subjective_weight": observer_session_score_weight[
                            "subjective_weight"
                        ],
                        "id": next_observer_session_score_weight_id,
                        "type_id": next_current_mgmt_id,
                    }
                )
    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit_document/gql/insert_audit_doc_management_all.gql",
            {
                "audit_document_mgmts": next_current_mgmt_list,
                "audit_documents": next_audit_documents,
                "audit_emails": next_audit_emails,
                "checklists": next_checklists,
                "checklist_items": next_checklist_items,
                "checklist_topics": next_checklist_topics,
                "observer_session_score_weights": next_observer_session_score_weights,
                "onsite_audit_score_items": next_onsite_audit_score_items,
                "onsite_audit_score_sheets": next_onsite_audit_score_sheets,
                "technical_inspection_categories": next_technical_inspection_categories,
                "technical_inspection_items": next_technical_inspection_items,
            },
        )
    return Detail(detail="同步成功")
