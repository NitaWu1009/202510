from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .schema import SYSTEM_LOGS_HEADERS

router = APIRouter()
security = HTTPBearer()


@router.get("/export", name="system_logs: export")
async def export_system_logs(
    code: str = None,
    content: str = None,
    name: str = None,
    user_name: str = None,
    start_at: date = None,
    end_at: date = None,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    file_type: FileType = FileType.docx,
):
    """匯出軌跡紀錄資料"""

    # check perm
    user = await check_user_perm(["logs-all-all"], credentials)

    # filter
    search_query = {}
    if code:
        search_query.update({"code": {"_iregex": code}})
    if name:
        search_query.update({"name": {"_eq": name}})
    if user_name:
        search_query.update({"user_name": {"_iregex": user_name}})
    if content:
        search_query.update({"content": {"_eq": content}})

    if start_at and end_at:
        search_query.update(
            {
                "created_at": {
                    "_gte": start_at.strftime("%Y-%m-%d"),
                    "_lte": end_at.strftime("%Y-%m-%d"),
                }
            }
        )
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/system_logs/gql/get_system_logs.gql",
            {"where": search_query},
        )
        data = resp["system_logs"]
    # write excel
    table_data = [
        [
            d["code"],
            d["name"],
            d["user_name"],
            d["created_at"],
            d["content"],
        ]
        for d in data
    ]
    byte_file = generate_file_with_table(
        file_type,
        "軌跡記錄結果",
        SYSTEM_LOGS_HEADERS,
        table_data,
        username="user.username",
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"軌跡記錄{file_type}")
        )
    }
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.SYSTEM_LOG_EXPORT,
        data={
            "code": code,
            "name": name,
            "user_name": user_name,
            "content": content,
            "start_at": start_at.strftime("%Y-%m-%d") if start_at else start_at,
            "end_at": end_at.strftime("%Y-%m-%d") if end_at else end_at,
            "file_type": file_type,
        },
    )
    return StreamingResponse(byte_file, headers=headers)
