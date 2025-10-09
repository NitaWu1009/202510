import logging
import math
import shutil
import zipfile
from datetime import date, datetime, time, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

import pandas as pd
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, status
from fastapi.datastructures import UploadFile
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pytz import timezone as tz

from app.authorities.resources import get_agency_by_id
from app.core.config import DATA_SEARCH_DIR, MEDIA_DIR
from app.helper.auth import verify_hasura_token
from app.helper.doc.resources import (
    extract_doc,
    get_keyword_num,
    return_stream_depends_path,
    unzip_file,
)
from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.graphql.client import get_gql_client
from app.helper.hasura import HasuraException
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload
from app.helper.utlis import (
    convert_date_to_tw_str,
    convert_dt_to_tw_str,
    get_dt_now_with_tz,
)
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .resources import get_date_range_by_year_month
from .schemas import (
    DataSearchOrderItem,
    DocResp,
    DownloadWithIdReq,
    SearchDocResp,
    UploadDoc,
    UploadMutiResp,
)

router = APIRouter()

security = HTTPBearer()


@router.get("", name="data search: search file", response_model=SearchDocResp)
async def search_file(
    source_id: UUID = None,
    authority_name: str = None,
    highter_name: str = None,
    central_name: str = None,
    security_level: str = None,
    year: int = None,
    month: int = None,
    upload_start_at: date = None,
    upload_end_at: date = None,
    agency_id: UUID = None,
    keyword: str = None,
    page: int = 1,
    page_num: int = 10,
    order_by: DataSearchOrderItem = DataSearchOrderItem.created_at,
    descending: bool = True,
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> SearchDocResp:
    """搜尋資料檢索"""
    # check perm
    user = await check_user_perm(["data-search-all-all"], credentials)

    search_query = {"is_active": {"_eq": True}}
    authority_query = {}
    if authority_name:
        authority_query.update({"authority_name": {"_eq": authority_name}})
    if highter_name:
        authority_query.update({"highter_name": {"_eq": highter_name}})
    if central_name:
        authority_query.update({"central_name": {"_eq": central_name}})
    if security_level:
        authority_query.update({"security_level": {"_eq": security_level}})
    if agency_id:
        agency = await get_agency_by_id(agency_id)
        authority_query.update({"type_name": {"_eq": agency["name"]}})
    if authority_query:
        search_query.update({"authority": authority_query})
    if year:
        start_date, end_date = get_date_range_by_year_month(year, month)
        search_query.update({"data_date": {"_gte": start_date, "_lte": end_date}})
    if source_id:
        search_query.update({"source_id": {"_eq": source_id}})
    if keyword:
        search_query.update({"content": {"_ilike": f"%{keyword}%"}})
    if upload_start_at and upload_end_at:
        taipei_tz = tz("Asia/Taipei")
        start_dt = datetime.combine(upload_start_at, time.min, tzinfo=taipei_tz)
        end_dt = datetime.combine(upload_end_at, time.max, tzinfo=taipei_tz)
        search_query.update({"created_at": {"_gte": start_dt, "_lte": end_dt}})
    elif upload_start_at or upload_end_at:
        raise HasuraException(
            status_code=400,
            message="必須同時包含開始日期及結束日期",
        )
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/data_search/gql/get_data_search.gql",
            {"where": search_query},
        )
        data = resp["data_search"]
        count = len(data)
    # TODO search from es
    resp_data = [
        DocResp(
            created_at=d["created_at"],
            data_date=d["data_date"],
            fname=d["fname"],
            download_url=f"/api/data_search/{d['id']}/download",
            id=d["id"],
            doc_updated_at=d["doc_updated_at"],
            search_count=get_keyword_num(keyword, d["content"]) if keyword else 0,
            authority_name=d["authority"]["authority_name"],
            highter_name=d["authority"]["highter_name"],
            central_name=d["authority"]["central_name"],
            level=(
                d["authority"]["security_level"]
                if d["authority"]["security_level"]
                else ""
            ),
            source=d["source"]["name"],
            agency=d["authority"]["type_name"] if d["authority"]["type_name"] else "",
        )
        for d in data
    ]
    resp_data = sorted(
        resp_data, key=lambda x: getattr(x, order_by), reverse=descending
    )
    # TODO update search count
    doc_ids = [d.id for d in resp_data]

    async with get_gql_client() as c:
        await c.execute("app/data_search/gql/update_search_count.gql", {"ids": doc_ids})

    # 接著分頁（模擬 offset & limit）
    paginated_data = resp_data[(page - 1) * page_num : (page - 1) * page_num + page_num]

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.DATA_SEARCH_QUERY,
        data={
            "source_id": source_id,
            "authority_name": authority_name,
            "highter_name": highter_name,
            "central_name": central_name,
            "security_level": security_level,
            "year": year,
            "month": month,
            "upload_start_at": upload_start_at,
            "upload_end_at": upload_end_at,
            "agency_id": agency_id,
            "keyword": keyword,
            "page": page,
            "page_num": page_num,
            "order_by": order_by,
            "descending": descending,
        },
    )
    return SearchDocResp(
        page_total=math.ceil(count / page_num),
        page=page,
        data=paginated_data,
    )


@router.post("/upload", name="data search: upload file", response_model=UploadMutiResp)
async def upload_file(
    background_tasks: BackgroundTasks,
    req: UploadDoc = Depends(),
    files: list[UploadFile] = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UploadMutiResp:
    """上傳文件
    - 副檔名限制: .pdf/.dox/.docx/.xlsx/.xls/.odt/.ods/.csv/.rtf
    - authority_id: authorities.id"""

    # check perm
    user = await check_user_perm(["data-search-all-all"], credentials)

    failed_files, file_details = [], []
    for file in files:
        timestamp = int(datetime.now(timezone.utc).timestamp())
        file_path = DATA_SEARCH_DIR / f"{timestamp}_{file.filename}"
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        try:
            content = extract_doc(file_path)
        except Exception as e:
            failed_files.append(file.filename)
            logging.error(f"讀取檔案異常: {e=}")
            continue
        # TODO using user input authorities_id, agency_id
        async with get_gql_client() as c:
            await c.execute(
                "app/data_search/gql/create_data_search.gql",
                {
                    "object": {
                        "authority_id": req.authority_id,
                        "data_date": req.data_date,
                        "fname": file.filename,
                        "fpath": file_path.relative_to(MEDIA_DIR).as_posix(),
                        "source_id": req.source_id,
                        "updated_by": user.username,
                        "content": content,
                    }
                },
            )
        file_details.append(
            {
                "authority_id": req.authority_id,
                "data_date": req.data_date,
                "fname": file.filename,
                "source_id": req.source_id,
            }
        )
    if failed_files:
        return UploadMutiResp(detail="上傳發生異常", failed_filenames=failed_files)
    # TODO insert into ES

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.DATA_SEARCH_ADD,
        data={"file_details": file_details},
    )
    return UploadMutiResp(detail="上傳成功")


@router.post(
    "/upload/zip", name="data search: upload file by zip", response_model=UploadMutiResp
)
async def upload_file_by_zip(
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UploadMutiResp:
    """批次上傳文件
    - 副檔名限制: .zip"""

    # check perm
    user = await check_user_perm(["data-search-all-all"], credentials)

    filename = file.filename
    if not filename or Path(filename).suffix.lower() != ".zip":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "壓縮檔副檔名應為 .zip 檔案")
    # unzip file
    timestamp = int(datetime.now(timezone.utc).timestamp())
    base_path = DATA_SEARCH_DIR / str(timestamp)
    try:
        fnames = unzip_file(BytesIO(await file.read()), base_path)
    except Exception as e:
        logging.error(f"解壓縮時發生錯誤。{e=}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"解壓縮時發生錯誤。{e=}")
    info_file_name = "list.xlsx"

    # check zip file
    info_fpath = base_path / info_file_name
    if not info_fpath.exists():
        shutil.rmtree(base_path)
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "壓縮檔內未包含 list.xlsx 檔案"
        )
    if info_file_name in fnames:
        fnames.remove(info_file_name)
    if not fnames and base_path.exists():
        shutil.rmtree(base_path)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "壓縮檔內未包含文件檔案")

    # get import list from list.xlsx
    df = pd.read_excel(info_fpath)
    df = df.applymap(lambda x: str(x) if pd.notna(x) else None)
    data = df.to_dict(orient="records")
    if len(data) < 1:
        base_path.rmdir()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "list.xlsx 資料格式有誤")

    # filter col description
    data = data[1:]
    if len(data) != len(fnames):
        base_path.rmdir()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "list.xlsx 內資料筆數與文件檔案數量不一致"
        )

    # check filename
    file_dict = {row["匯入檔案名稱"]: row for row in data}
    if set(file_dict.keys()) != set(fnames):
        base_path.rmdir()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "list.xlsx 內檔案名稱與實際文件檔案名稱不一致"
        )

    # get source, authorities from db
    async with get_gql_client() as c:
        results = await c.execute(
            "app/data_search/gql/get_phrases_by_codes.gql",
            {"codes": ["source"]},
        )
        phrases = results["phrases"]
        authorities = results["authorities"]

    source = {
        phrase["name"]: phrase["id"] for phrase in phrases if phrase["code"] == "source"
    }
    authorities = {authority["authority_name"]: authority for authority in authorities}
    failed_files = []

    for fname in fnames:
        # get file info
        file_info = file_dict[fname]

        # check info
        if file_info["資料源"] not in source:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f'{file_info["匯入檔案名稱"]} 的資料源"{file_info["資料源"]}"不在允許的規範內，應為「{", ".join(source.keys())}」',
            )
        if file_info["機關名稱"] not in authorities:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f'{file_info["匯入檔案名稱"]} 的機關名稱"{file_info["機關名稱"]}"不在允許的規範內，應為「{", ".join(authorities.keys())}」',
            )

        authority = authorities[file_info["機關名稱"]]
        timestamp = int(datetime.now(timezone.utc).timestamp())
        file_path = DATA_SEARCH_DIR / f"{timestamp}_{fname}"

        # save file
        with open(base_path / fname, "rb") as fin, open(file_path, "wb") as fout:
            fout.write(fin.read())
        try:
            content = extract_doc(file_path)
        except Exception as e:
            failed_files.append(file.filename)
            logging.error(f"讀取檔案異常: {e=}")
            continue
        # check data date
        year = file_info.get("資料年", 0)
        month = file_info.get("資料月", 0)
        if not year:
            base_path.rmdir()
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, f'{fname} 缺少"資料年"的資料'
            )
        if not month:
            if file_info["資料源"] not in ["維護計畫實施情形", "資安治理成熟度"]:
                base_path.rmdir()
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, f'{fname} 缺少"資料月"的資料'
                )
            month = 1
        async with get_gql_client() as c:
            await c.execute(
                "app/data_search/gql/create_data_search.gql",
                {
                    "object": {
                        "authority_id": authority["id"],
                        "data_date": date(int(year), int(month), 1),
                        "fname": file_path.name,
                        "fpath": file_path.relative_to(MEDIA_DIR).as_posix(),
                        "source_id": source[file_info["資料源"]],
                        "updated_by": user.username,
                        "content": content,
                    }
                },
            )
    shutil.rmtree(base_path)
    if failed_files:
        return UploadMutiResp(detail="上傳發生異常", failed_filenames=failed_files)
    # TODO insert into ES

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.DATA_SEARCH_IMPORT_MULTI,
    )
    return UploadMutiResp(detail="上傳成功")


@router.post("/download/multi")
async def download_zip(
    req: DownloadWithIdReq,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """批次下載文件"""
    # check perm
    user = await check_user_perm(["data-search-all-all"], credentials)
    zip_buffer = BytesIO()

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/data_search/gql/get_data_search.gql",
            {"where": {"id": {"_in": req.ids}}},
        )
        data = resp["data_search"]

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for d in data:
            file_path = MEDIA_DIR / d["fpath"]
            if not file_path.exists():
                raise HTTPException(status_code=404, detail=f"檔案不存在：{d.fname}")
            file_ext = file_path.suffix.lower()
            arcname = file_path.name

            with open(file_path, "rb") as f:
                file_bytes = BytesIO(f.read())

            # 對 PDF 加浮水印
            if file_ext == ".pdf":
                now = get_dt_now_with_tz()
                watermark_text = f"{user.username} {now.strftime('%Y-%m-%d %H:%M')}"
                watermarked_file = add_watermark_to_pdf(file_bytes, watermark_text)
                watermarked_file.seek(0)

                # 加入 zip
                zip_file.writestr(arcname, watermarked_file.read())

            else:
                file_bytes.seek(0)
                zip_file.writestr(arcname, file_bytes.read())

    zip_buffer.seek(0)

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.DATA_SEARCH_BATCH_EXPORT,
        data={**req.model_dump()},
    )
    headers = {"Content-Disposition": "attachment; filename=download.zip"}
    return StreamingResponse(zip_buffer, media_type="application/zip", headers=headers)


@router.get(
    "/{id}/download",
    name="data search: download file",
)
async def download_file(
    id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載文件"""
    # check perm
    user = await check_user_perm(["data-search-all-all"], credentials)

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/data_search/gql/get_data_by_id.gql",
            {"id": id},
        )
        data = resp["data_search_by_pk"]
    if not data:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    response = await return_stream_depends_path(
        data["fpath"], data["fname"], user.username
    )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.DATA_SEARCH_DOWNLOAD,
        data={"id": id},
    )
    return response


@router.get(
    "/export",
    name="data search: export",
)
async def export_search_file(
    source_id: UUID = None,
    authority_name: str = None,
    highter_name: str = None,
    central_name: str = None,
    security_level: str = None,
    year: int = None,
    month: int = None,
    agency_id: UUID = None,
    keyword: str = None,
    upload_start_at: date = None,
    upload_end_at: date = None,
    file_type: FileType = FileType.docx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出資料檢索"""
    # check perm
    user = await check_user_perm(["data-search-all-all"], credentials)
    search_query = {"is_active": {"_eq": True}}
    authority_query = {}
    if authority_name:
        authority_query.update({"authority_name": {"_eq": authority_name}})
    if highter_name:
        authority_query.update({"highter_name": {"_eq": highter_name}})
    if central_name:
        authority_query.update({"central_name": {"_eq": central_name}})
    if security_level:
        authority_query.update({"security_level": {"_eq": security_level}})
    if authority_query:
        search_query.update({"authority": authority_query})
    if year:
        start_date, end_date = get_date_range_by_year_month(year, month)
        search_query.update({"data_date": {"_gte": start_date, "_lte": end_date}})
    if source_id:
        search_query.update({"source_id": {"_eq": source_id}})
    if agency_id:
        search_query.update({"agency_id": {"_eq": agency_id}})
    if keyword:
        search_query.update({"content": {"_ilike": f"%{keyword}%"}})
    if upload_start_at and upload_end_at:
        taipei_tz = tz("Asia/Taipei")
        start_dt = datetime.combine(upload_start_at, time.min, tzinfo=taipei_tz)
        end_dt = datetime.combine(upload_end_at, time.max, tzinfo=taipei_tz)
        search_query.update({"created_at": {"_gte": start_dt, "_lte": end_dt}})
    elif upload_start_at or upload_end_at:
        raise HasuraException(
            status_code=400,
            message="必須同時包含開始日期及結束日期",
        )
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/data_search/gql/get_data_search.gql",
            {"where": search_query},
        )
        data = resp["data_search"]
    # TODO search from es
    # write excel
    table_title = [
        "資料源",
        "搜尋詞次數",
        "機關名稱",
        "上級機關",
        "中央目的事業主管機關",
        "機關類型",
        "資通安全等級",
        "資料年月",
        "檔案名稱",
        "上傳日期",
        "異動日期",
    ]

    table_data = [
        [
            d["source"]["name"],
            get_keyword_num(keyword, d["content"]) if keyword else 0,
            d["authority"]["authority_name"],
            (d["authority"]["highter_name"] if d["authority"]["highter_name"] else ""),
            (d["authority"]["central_name"] if d["authority"]["central_name"] else ""),
            d["authority"]["type_name"] if d["authority"]["type_name"] else "",
            (
                d["authority"]["security_level"]
                if d["authority"]["security_level"]
                else ""
            ),
            convert_date_to_tw_str(d["data_date"]),
            d["fname"],
            convert_dt_to_tw_str(d["created_at"]),
            convert_dt_to_tw_str(d["doc_updated_at"]),
        ]
        for d in data
    ]
    byte_file = generate_file_with_table(
        file_type, "資料檢索結果", table_title, table_data, username=user.username
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"資料檢索{file_type}")
        )
    }
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.DATA_SEARCH_EXPORT,
        data={
            "source_id": source_id,
            "authority_name": authority_name,
            "highter_name": highter_name,
            "central_name": central_name,
            "security_level": security_level,
            "year": year,
            "month": month,
            "upload_start_at": upload_start_at,
            "upload_end_at": upload_end_at,
            "agency_id": agency_id,
            "keyword": keyword,
            "file_type": file_type,
        },
    )
    return StreamingResponse(byte_file, headers=headers)


@router.post("/trigger/update", name="data search: trigger updated of data search")
async def trigger_data_search_update(
    hasura_model_payload: HasuraModelPayload, _=Depends(auth_hasura_model)
):
    """trigger update: update data search"""
    if hasura_model_payload.event.data["new"]:
        id = hasura_model_payload.event.data["new"]["id"]

    # update doc_updated_at
    async with get_gql_client() as c:
        await c.execute("app/data_search/gql/update_doc_updated_at.gql", {"id": id})


@router.post("/trigger/delete", name="data search: trigger deleted of data search")
async def trigger_data_search_delete(
    hasura_model_payload: HasuraModelPayload, _=Depends(auth_hasura_model)
):
    """trigger delete: delete data search"""
    fpath = hasura_model_payload.event.data["old"]["fpath"]
    dele_path = Path(MEDIA_DIR, fpath)
    # TODO delete es data
    if dele_path.exists():
        try:
            dele_path.unlink()
            logging.info(f"Deleted file: {fpath}")
        except Exception as e:
            logging.error(f"Error deleting {fpath}: {e}")
    else:
        logging.warning(f"File not found, cannot delete: {fpath}")
    return
