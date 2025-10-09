from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, status
from fastapi.datastructures import UploadFile
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import AUDIT_STATISTIC_GENERATOR_DIR, DASHBOARD_DIR, MEDIA_DIR
from app.helper.graphql.client import get_gql_client
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .schema import ALLOW_TABLEAU_EXT, MAX_FILE_SIZE, TableauFileType

router = APIRouter()

security = HTTPBearer()


@router.post(
    "/tableau/upload",
    name="audit statistic generator: upload file",
    response_model=Detail,
)
async def upload_file(
    title: str,
    file_type: TableauFileType,
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """上傳文件
    - 副檔名限制: .png"""

    timestamp = int(datetime.now(timezone.utc).timestamp())
    log_code = LogCode.DASHBOARD_TABLEAU_UPLOAD
    permission_check = "dashboard-all-all"
    base_path = DASHBOARD_DIR / "tableau" / str(timestamp)
    # check perm
    if file_type == TableauFileType.audit_statistic_generator:
        log_code = LogCode.AUDIT_STATISTIC_GENERATOR_TABLEAU_UPLOAD
        permission_check = "audit-statistic-generator-all-all"
        base_path = AUDIT_STATISTIC_GENERATOR_DIR / "tableau" / str(timestamp)
    user = await check_user_perm([permission_check], credentials)
    #

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="檔案大小上限為 20MB")

    file_path = base_path / file.filename

    # check ext
    if Path(file_path).suffix.lower() not in ALLOW_TABLEAU_EXT:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "只允許上傳 .png 格式")

    if not base_path.exists():
        base_path.mkdir(parents=True)
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    async with get_gql_client() as c:
        await c.execute(
            "app/audit_statistic_generator/gql/insert_tableau_data.gql",
            {
                "object": {
                    "filename": file.filename,
                    "fpath": Path(file_path).relative_to(MEDIA_DIR).as_posix(),
                    "title": title,
                    "type": file_type,
                }
            },
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={"title": title, "file_type": file_type, "fname": file.filename},
    )
    return Detail(detail="上傳成功")


@router.get(
    "/tableau/{id}/download",
    name="audit statistic generator: download file",
)
async def download_file(
    id: UUID,
    file_type: TableauFileType,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載檔案"""
    # check perm
    user = await check_user_perm(["audit-all-all"], credentials)

    log_code = LogCode.DASHBOARD_TABLEAU_DOWNLOAD
    permission_check = "dashboard-all-all"
    # check perm
    if file_type == TableauFileType.audit_statistic_generator:
        log_code = LogCode.AUDIT_STATISTIC_GENERATOR_TABLEAU_DOWNLOAD
        permission_check = "audit-statistic-generator-all-all"
    user = await check_user_perm([permission_check], credentials)

    # get report info
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_statistic_generator/gql/get_tableau_data.gql",
            {"id": id, "type": file_type},
        )
        data = resp["tableau_report"]
    if not data:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    fpath = MEDIA_DIR / data[0]["fpath"]
    if not fpath.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    file = open(fpath, mode="rb")

    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(data[0]["filename"])
        ),
        "Content-Type": "image/png",
    }

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={
            "id": id,
            "file_type": file_type,
            "fname": data[0]["filename"],
            "fpath": data[0]["fpath"],
        },
    )
    return StreamingResponse(file, headers=headers)
