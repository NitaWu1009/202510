import logging
import math
import tempfile
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, status
from fastapi.datastructures import UploadFile
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import AUDIT_DIR, MEDIA_DIR
from app.helper.auth import verify_hasura_token
from app.helper.doc.resources import get_keyword_num, unzip_file
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload
from app.helper.utlis import get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .resources import AuditsException, extract_order, get_audit_content_data
from .schemas import AuditLogs, AuditOrderItem, AuditSchema, SearchAuditResp

router = APIRouter()

security = HTTPBearer()


@router.get("", name="audit: search", response_model=SearchAuditResp)
async def search_audit(
    keyword: str = None,
    category_id: UUID = None,
    is_active: bool = None,
    page: int = 1,
    page_num: int = 10,
    order_by: AuditOrderItem = AuditOrderItem.id,
    descending: bool = True,
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> SearchAuditResp:
    """搜尋稽核準則"""

    # check perm
    user = await check_user_perm(["audit-all-all"], credentials)

    search_query = {"is_deleted": {"_eq": False}}
    if category_id:
        search_query.update({"category_id": {"_eq": category_id}})
    if is_active != None:
        search_query.update({"is_active": {"_eq": is_active}})
    if keyword:
        search_query.update({"content": {"_like": f"%{keyword}%"}})
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit/gql/get_audit_with_page.gql",
            {"where": search_query},
        )
        data = resp["audits"]
        count = len(data)

    resp_data = []
    for d in data:
        audit_logs = [node["id"] for node in d["audit_logs_aggregate"]["nodes"]]
        audit_log_lastest_id = d["audit_logs"][0]["id"]
        resp_data.append(
            AuditSchema(
                audit_category_id=d["audit_category"]["id"],
                audit_category_name=d["audit_category"]["name"],
                search_count=get_keyword_num(keyword, d["content"]) if keyword else 0,
                is_active=d["is_active"],
                name=d["name"],
                id=d["id"],
                init_content=d["init_content"],
                template=d["template"],
                audit_logs=AuditLogs(count=len(audit_logs), ids=audit_logs),
                audit_log_lastest_id=audit_log_lastest_id,
                audit_logs_count=len(audit_logs),
            )
        )
    resp_data = sorted(
        resp_data, key=lambda x: getattr(x, order_by), reverse=descending
    )
    # 接著分頁（模擬 offset & limit）
    paginated_data = resp_data[(page - 1) * page_num : (page - 1) * page_num + page_num]
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_QUERY,
        data={
            "keyword": keyword,
            "category_id": category_id,
            "is_active": is_active,
            "page": page,
            "page_num": page_num,
            "order_by": order_by,
            "descending": descending,
        },
    )
    return SearchAuditResp(
        page_total=math.ceil(count / page_num),
        page=page,
        data=paginated_data,
    )


@router.post("/upload", name="audit: upload zip file", response_model=Detail)
async def upload_audit_zip(
    audits_logs_id: UUID,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """上傳稽核準則文件
    - 副檔名限制: .zip"""

    # check perm
    user = await check_user_perm(["audit-all-all"], credentials)

    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit/gql/get_audit_by_logs_id.gql",
            {"id": audits_logs_id},
        )
        audits_log = results["audit_logs_by_pk"]
        audit_categories = {
            audit_category["name"]: audit_category["id"]
            for audit_category in results["audit_categories"]
        }
    if not audits_log:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{audits_logs_id} not found.")
    if audits_log["audits_content_units"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"此版本已有匯入資料")
    filename = file.filename
    if not filename or Path(filename).suffix.lower() != ".zip":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "壓縮檔副檔名應為 .zip 檔案")

    # 解壓縮 .zip
    timestamp = int(datetime.now(timezone.utc).timestamp())
    base_path = AUDIT_DIR / str(audits_logs_id) / str(timestamp)
    try:
        attachments = unzip_file(BytesIO(await file.read()), base_path)
    except Exception as e:
        logging.error(f"解壓縮時發生錯誤。{e=}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"解壓縮時發生錯誤。{e=}")

    # 取得內文
    fname = "list.xlsx"
    content_fpath = base_path / fname
    if not content_fpath.exists():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "壓縮檔內未包含 list.xlsx 檔案"
        )
    audit_category = audits_log["audit"]["audit_category"]["name"]
    try:
        result = get_audit_content_data(content_fpath, audits_logs_id, audit_category)
    except AuditsException as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    except Exception as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))

    # 附件資料
    attachments = sorted(attachments, key=extract_order)
    attachments.remove(fname)
    attachments = [
        {
            "fname": attachment,
            "fpath": Path(base_path, attachment).relative_to(MEDIA_DIR).as_posix(),
            "order": i,
            "audit_logs_id": audits_logs_id,
        }
        for i, attachment in enumerate(attachments)
    ]
    category_id = audit_categories.get(result.category_name, None)
    if not category_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f'類型應為{"、".join(audit_categories.keys())}'
        )
    async with get_gql_client() as c:
        await c.execute(
            "app/audit/gql/upload_audit.gql",
            {
                "audits_id": audits_log["audit_id"],
                "category_id": category_id,
                "template": result.template,
                "name": result.audits_name,
                "is_active": result.is_active,
                "init_content": result.init_content,
                "attachments": attachments,
                "content_units": [unit.model_dump() for unit in result.content_unit],
                "updated_at": "now()",
                "updated_by": user.username,
                "audits_logs_id": audits_logs_id,
            },
        )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_IMPORT,
        data={
            "audits_logs_id": audits_logs_id,
        },
    )
    return Detail(detail="上傳成功")


@router.post(
    "/attachment/upload",
    name="audit: upload attachment",
    response_model=Detail,
)
async def upload_attachment(
    audits_logs_id: UUID,
    order: int,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """上傳文件
    - 副檔名限制: .pdf/.dox/.docx/.xlsx/.xls/.odt/.ods/.csv/.rtf"""

    # check perm
    user = await check_user_perm(["audit-all-all"], credentials)

    # check audits_logs_id
    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit/gql/get_audit_by_logs_id.gql",
            {"id": audits_logs_id},
        )
        audits_log = results["audit_logs_by_pk"]
    if not audits_log:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{audits_logs_id} not found.")

    #
    timestamp = int(datetime.now(timezone.utc).timestamp())
    base_path = AUDIT_DIR / str(audits_logs_id) / str(timestamp)

    file_path = base_path / file.filename
    if not base_path.exists():
        base_path.mkdir(parents=True)
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    async with get_gql_client() as c:
        await c.execute(
            "app/audit/gql/upload_attachment.gql",
            {
                "object": {
                    "fname": file.filename,
                    "fpath": Path(file_path).relative_to(MEDIA_DIR).as_posix(),
                    "audit_logs_id": audits_logs_id,
                    "order": order,
                }
            },
        )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_UPLOAD_ATTACHMENT,
        data={"audits_logs_id": audits_logs_id, "order": order, "fname": file.filename},
    )
    return Detail(detail="上傳成功")


@router.get(
    "/attachment/{id}/download",
    name="audit: download attachment file",
)
async def download_file(
    id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載附件"""
    # check perm
    user = await check_user_perm(["audit-all-all"], credentials)

    # get attachment info
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit/gql/get_attachment.gql",
            {"id": id},
        )
        data = resp["audits_attachment"]
    if not data:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")
    fpath = MEDIA_DIR / data[0]["fpath"]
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
            quote(data[0]["fname"])
        )
    }
    # TODO logs
    return StreamingResponse(file, headers=headers)


@router.get(
    "/{audits_id}/export",
    name="audit: export",
)
async def export_audit_zip(
    audits_id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出稽核準則檔案"""
    # check perm
    user = await check_user_perm(["audit-all-all"], credentials)

    # get audit data
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit/gql/get_audit_data_by_audit_id.gql",
            {"id": audits_id},
        )
        data = resp["audit_logs"]
    if not data:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Data not found.")
    audits_attachments = [
        attachment
        for attachment in data[0]["audits_attachments"]
        if attachment["is_deleted"] == False
    ]
    audits_content_units = data[0]["audits_content_units"]
    audits_content_units = sorted(audits_content_units, key=lambda x: (x["order"]))

    audit = data[0]["audit"]
    audit_type = audit["audit_category"]["name"]
    audit_status = "無" if audit["name"] else "已廢止"

    if audit_type == "資安法FAQ":
        rows = [
            {
                "類型": "(必填)",
                "名稱": "(必填)",
                "起始文字": "(必填)",
                "狀態": "(必填)",
                "版型": "(必填)",
                "問題": None,
                "回覆": None,
                "順序": None,
            }
        ]
        chapters = [
            i
            for i in audits_content_units
            if i["level"] == "chapter" and i["is_deleted"] == False
        ]
        for i, chapter in enumerate(chapters):
            rows.append(
                {
                    "類型": audit_type if i == 0 else None,
                    "名稱": audit["name"] if i == 0 else None,
                    "起始文字": audit["init_content"] if i == 0 else None,
                    "狀態": audit_status if i == 0 else None,
                    "版型": audit["template"] if i == 0 else None,
                    "問題": chapter["code"] if chapter else None,
                    "回覆": chapter["name"] if chapter else None,
                    "順序": chapter["order"] if chapter else None,
                }
            )
            # col names
        column_order = [
            "類型",
            "名稱",
            "起始文字",
            "狀態",
            "版型",
            "問題",
            "回覆",
            "順序",
        ]
        df = pd.DataFrame(rows)[column_order]
    else:
        rows = [
            {
                "類型": "(必填)",
                "名稱": "(必填)",
                "起始文字": "(必填)",
                "狀態": "(必填)",
                "版型": "(必填)",
                "章節名稱": None,
                "章節順序": None,
                "條代碼": None,
                "條名稱": None,
                "條順序": None,
                "項代碼": None,
                "項名稱": None,
                "項順序": None,
                "款代碼": None,
                "款名稱": None,
                "款順序": None,
            }
        ]
        # audits mapping
        chapters = {
            i["id"]: i
            for i in audits_content_units
            if i["level"] == "chapter" and i["is_deleted"] == False
        }
        articles = {
            i["id"]: i
            for i in audits_content_units
            if i["level"] == "article" and i["is_deleted"] == False
        }
        sections = {
            i["id"]: i
            for i in audits_content_units
            if i["level"] == "section" and i["is_deleted"] == False
        }
        clauses = [
            i
            for i in audits_content_units
            if i["level"] == "clause" and i["is_deleted"] == False
        ]
        # build data for excel
        for i, clause in enumerate(clauses):
            section = (
                sections.get(clause["parent_id"]) if clause["order"] == 1 else None
            )
            article = (
                articles.get(section["parent_id"])
                if section and section["order"] == 1
                else None
            )
            chapter = (
                chapters.get(article["parent_id"])
                if article and article["order"] == 1
                else None
            )
            chapter_order = int(chapter["order"]) if chapter else None
            article_order = int(article["order"]) if article else None
            section_order = int(section["order"]) if section else None
            clause_order = int(clause["order"])
            is_first_rows = (
                True
                if article_order == 1
                and chapter_order == 1
                and section_order == 1
                and clause_order == 1
                else False
            )
            rows.append(
                {
                    "類型": audit_type if is_first_rows else None,
                    "名稱": audit["name"] if is_first_rows else None,
                    "起始文字": audit["init_content"] if is_first_rows else None,
                    "狀態": audit_status if is_first_rows else None,
                    "版型": audit["template"] if is_first_rows else None,
                    "章節名稱": chapter["name"] if chapter else None,
                    "章節順序": chapter["order"] if chapter else None,
                    "條代碼": article["code"] if article else None,
                    "條名稱": article["name"] if article else None,
                    "條順序": article["order"] if article else None,
                    "項代碼": section["code"] if section else None,
                    "項名稱": section["name"] if section else None,
                    "項順序": section["order"] if section else None,
                    "款代碼": clause["code"],
                    "款名稱": clause["name"],
                    "款順序": clause_order,
                }
            )
        if not clauses and not sections and not articles and not chapters:
            rows.append(
                {
                    "類型": audit_type,
                    "名稱": audit["name"],
                    "起始文字": audit["init_content"],
                    "狀態": audit_status,
                    "版型": audit["template"],
                    "章節名稱": None,
                    "章節順序": None,
                    "條代碼": None,
                    "條名稱": None,
                    "條順序": None,
                    "項代碼": None,
                    "項名稱": None,
                    "項順序": None,
                    "款代碼": None,
                    "款名稱": None,
                    "款順序": None,
                }
            )
        elif not articles:
            # audits mapping
            chapters = [
                i
                for i in audits_content_units
                if i["level"] == "chapter" and i["is_deleted"] == False
            ]
            for i, chapter in enumerate(chapters):
                chapter_order = int(chapter["order"]) if chapter else None
                is_first_rows = True if chapter_order == 1 else False
                rows.append(
                    {
                        "類型": audit_type if is_first_rows else None,
                        "名稱": audit["name"] if is_first_rows else None,
                        "起始文字": audit["init_content"] if is_first_rows else None,
                        "狀態": audit_status if is_first_rows else None,
                        "版型": audit["template"] if is_first_rows else None,
                        "章節名稱": chapter["name"] if chapter else None,
                        "章節順序": chapter_order,
                        "條代碼": None,
                        "條名稱": None,
                        "條順序": None,
                        "項代碼": None,
                        "項名稱": None,
                        "項順序": None,
                        "款代碼": None,
                        "款名稱": None,
                        "款順序": None,
                    }
                )
        elif not sections:
            # audits mapping
            chapters = {
                i["id"]: i
                for i in audits_content_units
                if i["level"] == "chapter" and i["is_deleted"] == False
            }
            articles = [
                i
                for i in audits_content_units
                if i["level"] == "article" and i["is_deleted"] == False
            ]
            for i, article in enumerate(articles):
                chapter = (
                    chapters.get(article["parent_id"])
                    if article and article["order"] == 1
                    else None
                )
                chapter_order = int(chapter["order"]) if chapter else None
                article_order = int(article["order"]) if article else None
                is_first_rows = (
                    True if article_order == 1 and chapter_order == 1 else False
                )
                rows.append(
                    {
                        "類型": audit_type if is_first_rows else None,
                        "名稱": audit["name"] if is_first_rows else None,
                        "起始文字": audit["init_content"] if is_first_rows else None,
                        "狀態": audit_status if is_first_rows else None,
                        "版型": audit["template"] if is_first_rows else None,
                        "章節名稱": chapter["name"] if chapter else None,
                        "章節順序": chapter_order,
                        "條代碼": article["code"] if article else None,
                        "條名稱": article["name"] if article else None,
                        "條順序": article_order,
                        "項代碼": None,
                        "項名稱": None,
                        "項順序": None,
                        "款代碼": None,
                        "款名稱": None,
                        "款順序": None,
                    }
                )

        elif not clauses:
            # audits mapping
            chapters = {
                i["id"]: i
                for i in audits_content_units
                if i["level"] == "chapter" and i["is_deleted"] == False
            }
            articles = {
                i["id"]: i
                for i in audits_content_units
                if i["level"] == "article" and i["is_deleted"] == False
            }
            sections = [
                i
                for i in audits_content_units
                if i["level"] == "section" and i["is_deleted"] == False
            ]
            for i, section in enumerate(sections):
                article = (
                    articles.get(section["parent_id"])
                    if section["order"] == 1
                    else None
                )
                chapter = (
                    chapters.get(article["parent_id"])
                    if article and article["order"] == 1
                    else None
                )
                chapter_order = int(chapter["order"]) if chapter else None
                article_order = int(article["order"]) if article else None
                section_order = int(section["order"]) if section else None
                is_first_rows = (
                    True
                    if article_order == 1 and chapter_order == 1 and section_order == 1
                    else False
                )
                rows.append(
                    {
                        "類型": audit_type if is_first_rows else None,
                        "名稱": audit["name"] if is_first_rows else None,
                        "起始文字": audit["init_content"] if is_first_rows else None,
                        "狀態": audit_status if is_first_rows else None,
                        "版型": audit["template"] if is_first_rows else None,
                        "章節名稱": chapter["name"] if chapter else None,
                        "章節順序": chapter_order,
                        "條代碼": article["code"] if article else None,
                        "條名稱": article["name"] if article else None,
                        "條順序": article_order,
                        "項代碼": section["code"] if section else None,
                        "項名稱": section["name"] if section else None,
                        "項順序": section_order,
                        "款代碼": None,
                        "款名稱": None,
                        "款順序": None,
                    }
                )

        # col names
        column_order = [
            "類型",
            "名稱",
            "起始文字",
            "狀態",
            "版型",
            "章節名稱",
            "章節順序",
            "條代碼",
            "條名稱",
            "條順序",
            "項代碼",
            "項名稱",
            "項順序",
            "款代碼",
            "款名稱",
            "款順序",
        ]
        # 取出第一列 (index=0)
        df = pd.DataFrame(rows)[column_order]
        first_row = df.iloc[[0]]
        # 取出要排序的部分 (index=1 之後)
        other_rows = df.iloc[1:]
        other_rows = other_rows.sort_values(
            by=["章節順序", "條順序", "項順序", "款順序"],
            ascending=[True, True, True, True],  # 每個欄位要不要升冪/降冪
        )
        df = pd.concat([first_row, other_rows]).reset_index(drop=True)
    # create tempfile and save to Excel, zip file
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        excel_path = tmpdir / "exported_data.xlsx"
        zip_path = tmpdir / "data_export.zip"

        # save excel
        df.to_excel(excel_path, index=False)

        # create .zip
        with zipfile.ZipFile(zip_path, "w") as zipf:
            zipf.write(excel_path, arcname="list.xlsx")
            # add attachment
            for attachment in audits_attachments:
                actual_file = MEDIA_DIR / attachment["fpath"]
                if actual_file.exists():
                    zipf.write(actual_file, arcname=attachment["fname"])
        zip_bytes = BytesIO(zip_path.read_bytes())
        zip_bytes.seek(0)

        headers = {
            "Content-Disposition": "attachment; filename*=utf-8''{}".format(
                quote(f"稽核準則.zip")
            )
        }

        response = StreamingResponse(
            zip_bytes, media_type="application/zip", headers=headers
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_EXPORT,
        data={"audits_id": audits_id, "audit_type": audit_type},
    )
    return response


@router.post(
    "/trigger/update", name="audit: trigger updated of audit content and init_content"
)
async def trigger_audit_update(
    hasura_model_payload: HasuraModelPayload, _=Depends(auth_hasura_model)
):
    """trigger update: update data search"""
    if hasura_model_payload.table.name == "audits_content_unit":
        if hasura_model_payload.event.data["new"]:
            audits_logs_id = hasura_model_payload.event.data["new"]["audit_logs_id"]
        if hasura_model_payload.event.data["old"]:
            audits_logs_id = hasura_model_payload.event.data["old"]["audit_logs_id"]

        # check audits_logs_id
        async with get_gql_client() as c:
            results = await c.execute(
                "app/audit/gql/get_audit_by_logs_id.gql",
                {"id": audits_logs_id},
            )
            audit_id = results["audit_logs_by_pk"]["audit_id"]

    if hasura_model_payload.table.name == "audits":
        audit = hasura_model_payload.event.data["new"]
        if audit:
            audit_id = audit["id"]
            if audit["is_deleted"]:
                return

    # get content
    async with get_gql_client() as c:
        results = await c.execute(
            "app/audit/gql/get_audit_content_for_count.gql",
            {"id": audit_id},
        )
        audit_logs = results["audit_logs"]
    if not audit_logs:
        audit = hasura_model_payload.event.data["new"]
        content_list = [audit["name"], audit["init_content"]]
    else:
        audit = results["audit_logs"][0]["audit"]
        audits_content_units = results["audit_logs"][0]["audits_content_units"]
        content_list = [audit["name"], audit["init_content"]]
        for audits_content_unit in audits_content_units:
            if audits_content_unit["is_deleted"]:
                continue
            content_list.extend(
                [
                    audits_content_unit.get("code", ""),
                    audits_content_unit.get("name", ""),
                ]
            )

    content = "\n".join([c for c in content_list if isinstance(c, str)])

    # update audit content
    async with get_gql_client() as c:
        await c.execute(
            "app/audit/gql/update_audit_content.gql",
            {"id": audit_id, "content": content},
        )
