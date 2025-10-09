import logging
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status

from app.core.config import AUDIT_DOC_DIR, MEDIA_DIR
from app.helper.doc.resources import unzip_file
from app.helper.graphql.client import get_gql_client

from .schemas import DocumentType, ImportDocumentType


async def get_type_id_by_year_type(year: int, doc_type: str):
    """取得指定年份對應類型的 type id"""
    mappings = await get_audit_doc_mgmt_mapping(year, [doc_type])
    if not mappings:
        return None
    return mappings[0]["id"]


def generate_deleted_filename(fpath: Path) -> Path:
    """將舊的檔案路徑標記為刪除"""
    if not fpath.exists():
        raise FileNotFoundError(f"File not found: {fpath}")

    timestamp = int(datetime.now(timezone.utc).timestamp())
    new_name = f"{fpath.stem}_{timestamp}_deleted{fpath.suffix}"
    new_fpath = fpath.with_name(new_name)

    fpath.rename(new_fpath)
    return new_fpath


async def get_audit_doc_mgmt_mapping(
    year: int, types: list[str]
) -> list[dict[str, str]]:
    """取得稽核文件管理對應"""
    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit_document/gql/get_audit_doc_management_mapping.gql",
            {"year": year, "types": types},
        )
        return results["audit_document_mgmt"]


async def get_audit_docs(type_code: DocumentType | ImportDocumentType, year: int):
    """取得檔案資訊"""
    query = {"type": type_code, "year": year}
    async with get_gql_client() as c:
        results = await c.execute("app/audit_document/gql/get_audit_docs.gql", query)
        if not results["audit_document_mgmt"]:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="找不到稽核文件")
        return [
            doc
            for doc in results["audit_document_mgmt"][0]["audit_documents"]
            if not doc["is_deleted"]
        ]


async def update_audit_doc_depends_id(id: UUID, fpath: Path):
    """更新檔案路徑到資料庫"""
    async with get_gql_client() as c:
        await c.execute(
            "app/audit_document/gql/update_audit_doc_by_id.gql",
            {"id": id, "fpath": fpath.relative_to(MEDIA_DIR).as_posix()},
        )


async def update_audit_docs(objects: list):
    """更新多筆檔案路徑到資料庫"""
    async with get_gql_client() as c:
        await c.execute(
            "app/audit_document/gql/update_audit_doc_multi.gql",
            {"updates": objects},
        )


async def insert_audit_doc(year: int, docs: list):
    """新增檔案到資料庫"""
    types = {doc["type"] for doc in docs}
    mappings = await get_audit_doc_mgmt_mapping(year, list(types))
    type_mappings = {m["code"]: m["id"] for m in mappings}
    transformed_docs = [
        {"type_id": type_mappings[doc.pop("type")], **doc} for doc in docs
    ]
    if transformed_docs:
        async with get_gql_client() as c:
            await c.execute(
                "app/audit_document/gql/insert_audit_docs.gql",
                {"objects": transformed_docs},
            )


async def upload_document(
    doc_type: DocumentType,
    year: int,
    file: UploadFile,
) -> None:
    """上傳稽核文件"""
    timestamp = int(datetime.now(timezone.utc).timestamp())
    fname = file.filename

    docs = await get_audit_docs(doc_type, year)
    docs_mapping = {doc["fname"]: doc for doc in docs}
    fpath = Path(AUDIT_DOC_DIR, doc_type, str(year), f"{timestamp}_{fname}")
    await save_document(fpath, file)
    if doc_type == DocumentType.observer_nda:
        fname = "觀察員保密切結書.pdf"
    if doc_type == DocumentType.observer_privacy_consent:
        fname = "觀察員個資同意書.pdf"
    if doc_type == DocumentType.committee_nda:
        fname = "稽核委員保密切結書.pdf"
    if doc_type == DocumentType.committee_privacy_consent:
        fname = "稽核委員個資同意書.pdf"

    doc = docs_mapping.get(fname)
    if doc:
        if str(year) in doc["fpath"]:
            try:
                generate_deleted_filename(MEDIA_DIR / doc["fpath"])
            except FileNotFoundError as e:
                logging.warning(e)
        await update_audit_doc_depends_id(doc["id"], fpath)
    else:
        await insert_audit_doc(
            year,
            [
                {
                    "type": doc_type,
                    "fpath": fpath.relative_to(MEDIA_DIR).as_posix(),
                    "fname": fname,
                }
            ],
        )
    return fpath


async def save_document(fpath: Path, file: UploadFile):
    """寫入檔案"""
    # 確保目錄存在
    fpath.parent.mkdir(parents=True, exist_ok=True)
    with open(fpath, "wb") as f:
        content = await file.read()
        f.write(content)


async def import_document(
    doc_type: DocumentType,
    year: int,
    file: UploadFile,
) -> None:
    """匯入稽核文件"""
    timestamp = int(datetime.now(timezone.utc).timestamp())

    docs = await get_audit_docs(doc_type, year)
    docs_mapping = {doc["fname"]: doc for doc in docs}
    base_path = Path(AUDIT_DOC_DIR, doc_type, str(year))
    try:
        attachments = unzip_file(BytesIO(await file.read()), base_path)
    except Exception as e:
        logging.error(f"解壓縮時發生錯誤。{e=}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"解壓縮時發生錯誤。{e=}")

    # check file type
    if not all(Path(name).suffix.lower() == ".pdf" for name in attachments):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="只允許上傳 PDF 檔案"
        )

    insert_docs, update_docs = [], []
    for attachment in attachments:
        # rename
        fpath = base_path / attachment

        new_name = f"{timestamp}_{attachment}"
        new_fpath = fpath.with_name(new_name)
        fpath.rename(new_fpath)

        doc = docs_mapping.get(attachment)
        if doc:
            generate_deleted_filename(MEDIA_DIR / doc["fpath"])
            update_docs.append(
                {
                    "where": {"id": {"_eq": doc["id"]}},
                    "_set": {"fpath": new_fpath.relative_to(MEDIA_DIR).as_posix()},
                }
            )
        else:
            insert_docs.append(
                {
                    "type": doc_type,
                    "fpath": new_fpath.relative_to(MEDIA_DIR).as_posix(),
                    "fname": attachment,
                }
            )

    if update_docs:
        await update_audit_docs(update_docs)
    if insert_docs:
        await insert_audit_doc(year, insert_docs)
