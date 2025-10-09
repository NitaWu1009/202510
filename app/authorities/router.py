from io import BytesIO
from urllib.parse import quote

import msoffcrypto
import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, status
from fastapi.datastructures import UploadFile
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.generate.file import generate_file_with_table
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .resources import (
    AGENCIES,
    AUTHORITIES_HEADERS,
    INFRASTRUCTURES,
    LEVELS,
    PROPERTY_NAMES,
)

router = APIRouter()
security = HTTPBearer()


@router.post("/upload", name="authorities: upload file", response_model=Detail)
async def upload_file(
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """上傳文件
    - 副檔名限制: .xlsx / .xls"""

    # check perm
    user = await check_user_perm(["authorities-management-all-all"], credentials)

    if not file.filename.endswith((".xlsx", ".xls")):
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUTHORITIES_IMPORT,
            extra_text="匯入失敗（僅支援 Excel 檔案）",
        )
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "僅支援 Excel 檔案")

    decrypted_workbook = BytesIO()

    try:
        # 嘗試使用密碼解密
        office_file = msoffcrypto.OfficeFile(file.file)
        office_file.load_key(password="23808781")
        office_file.decrypt(decrypted_workbook)
        decrypted_workbook.seek(0)

        wb = openpyxl.load_workbook(filename=decrypted_workbook)
        sheet = wb.active

    except Exception:
        # 解密失敗：嘗試用 pandas 直接讀原始 Excel
        try:
            wb = openpyxl.load_workbook(filename=file.file)
            sheet = wb.active

        except Exception as e:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.AUTHORITIES_IMPORT,
                extra_text=f"無法解析 Excel 檔案: {e}",
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"匯入失敗（無法解析 Excel 檔案: {e}）",
            )

    # 取得標題列
    headers = [cell.value for cell in sheet[1] if cell.value]

    # 確保標題符合預期，但順序可能不同
    if not set(headers) >= set(AUTHORITIES_HEADERS):
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUTHORITIES_IMPORT,
            extra_text=f"匯入失敗（標題名稱不符合: {headers}）",
        )
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"標題名稱不符合: {headers}")
    header_index_map = {
        header: headers.index(header)
        for header in AUTHORITIES_HEADERS
        if header in headers
    }
    async with get_gql_client() as c:
        result = await c.execute(
            "app/authorities/gql/get_all_authorities.gql",
            {"where": {}},
        )
    exist_authorities = {
        authority["authority_name"]: authority for authority in result["authorities"]
    }
    authorities = []

    resp_result = {"imported_count": 0, "total_rows": 0, "error_rows": []}
    for idx, row in enumerate(sheet.iter_rows(min_row=3, values_only=True), start=3):
        # 檢查是否整行皆為 None 或空白字串
        if all(cell is None or str(cell).strip() == "" for cell in row):
            continue  # 跳過空行
        resp_result["total_rows"] += 1
        error_messages = []
        if (
            row[header_index_map["機關名稱"]] is None
            or row[header_index_map["機關OID"]] is None
        ):
            error_messages.append("機關名稱或機關OID不得為空")

        is_infrastructure = None
        if (
            row[header_index_map["是否為關鍵基礎設施提供者或業務涉及關鍵基礎設施事項"]]
            == "是"
        ):
            is_infrastructure = True
        elif (
            row[header_index_map["是否為關鍵基礎設施提供者或業務涉及關鍵基礎設施事項"]]
            == "否"
        ):
            is_infrastructure = False

        infrastructure = row[header_index_map["關鍵基礎設施八大領域"]]
        if infrastructure and infrastructure not in INFRASTRUCTURES:
            error_messages.append(
                f"關鍵基礎設施八大領域資料應為以下選項：{'、'.join(INFRASTRUCTURES)}"
            )

        security_level = row[header_index_map["資通安全責任等級"]]
        if security_level and security_level not in LEVELS:
            error_messages.append(
                f"資通安全責任等級資料應為以下選項：{'、'.join(LEVELS)}"
            )

        type_name = row[header_index_map["公務機關/特定非公務機關"]]
        if type_name and type_name not in AGENCIES:
            error_messages.append(
                f"公務機關/特定非公務機關資料應為以下選項：{'、'.join(AGENCIES)}"
            )

        property_name = row[header_index_map["屬性"]]
        if property_name and property_name not in PROPERTY_NAMES:
            error_messages.append(f"屬性資料應為以下選項：{'、'.join(PROPERTY_NAMES)}")
        authority = {
            "updated_by": user.username,
            "authority_name": row[header_index_map["機關名稱"]],
            "authority_oid": str(row[header_index_map["機關OID"]]),
            "order": 0,
            "security_level": security_level,
            "type_name": type_name,
            "property_name": property_name,
            "sub_property_name": row[header_index_map["次屬性"]],
            "is_infrastructure": is_infrastructure,
            "infrastructure": infrastructure,
            "updated_notes": row[header_index_map["異動註記"]],
        }
        highter_name = row[header_index_map["上級機關名稱"]]
        if highter_name:
            highter_authority = exist_authorities.get(highter_name, {})
            if not highter_authority:
                error_messages.append(f"上級機關名稱'{highter_name}'不存在於現有資料")
            else:
                authority.update({"highter_authority_id": highter_authority["id"]})

        parent_name = row[header_index_map["上一級機關名稱"]]
        if parent_name:
            parent_authority = exist_authorities.get(parent_name, {})
            if not parent_authority:
                error_messages.append(f"上一級機關名稱'{parent_name}'不存在於現有資料")
            else:
                authority.update({"parent_authority_id": parent_authority["id"]})

        report_name = row[header_index_map["提報機關名稱"]]
        if report_name:
            report_authority = exist_authorities.get(report_name, {})
            if not report_authority:
                error_messages.append(f"提報機關名稱'{report_name}'不存在於現有資料")
            else:
                authority.update({"report_authority_id": report_authority["id"]})

        central_name = row[header_index_map["中央目的事業主管機關名稱"]]
        if central_name:
            central_authority = exist_authorities.get(central_name, {})
            if not central_authority:
                error_messages.append(
                    f"中央目的事業主管機關名稱'{central_name}'不存在於現有資料"
                )
            else:
                authority.update({"central_authority_id": central_authority["id"]})

        new_authority_name = row[header_index_map["新所屬機關"]]
        if new_authority_name:
            new_authority = exist_authorities.get(new_authority_name, {})
            if not new_authority:
                error_messages.append(f"新所屬機關名稱'{central_name}'不存在於現有資料")
            else:
                authority.update({"new_authority_id": new_authority["id"]})

        if error_messages:
            resp_result["error_rows"].append({"row": idx, "errors": error_messages})
            continue
        authorities.append(authority)
    if resp_result["error_rows"]:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUTHORITIES_IMPORT,
            data=resp_result,
            extra_text="匯入失敗",
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=resp_result)
    async with get_gql_client() as c:
        await c.execute(
            "app/authorities/gql/create_authorities.gql",
            {"objects": authorities},
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUTHORITIES_IMPORT,
        extra_text="匯入成功",
    )
    return Detail(detail="匯入成功")


@router.get("/export", name="authorities: export")
async def export_authorities(
    keyword: str = None,
    type_name: str = None,
    security_level: str = None,
    infrastructure: str = None,
    is_infrastructure: bool = None,
    file_type: FileType = FileType.xlsx,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出機關管理資料"""

    # check perm
    user = await check_user_perm(["authorities-management-all-all"], credentials)

    # filter
    search_query = {"is_active": {"_eq": True}}
    if is_infrastructure:
        search_query.update({"is_infrastructure": {"_eq": is_infrastructure}})
    if type_name:
        search_query.update({"type_name": {"_eq": type_name}})
    if security_level:
        search_query.update({"security_level": {"_eq": security_level}})
    if infrastructure:
        search_query.update({"infrastructure": {"_eq": infrastructure}})

    if keyword:
        keyword_exp = [
            {"authority_name": {"_iregex": keyword}},
            {"report_name": {"_iregex": keyword}},
            {"central_name": {"_iregex": keyword}},
            {"highter_name": {"_iregex": keyword}},
            {"parent_name": {"_iregex": keyword}},
            {"property_name": {"_iregex": keyword}},
            {"sub_property_name": {"_iregex": keyword}},
            {"updated_notes": {"_iregex": keyword}},
        ]
        search_query.update({"_or": keyword_exp})

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/authorities/gql/get_all_authorities.gql",
            {"where": search_query},
        )
        data = resp["authorities"]
    table_data = [
        [
            d["authority_name"],
            d["authority_oid"],
            d["highter_name"],
            d["highter_authority_id"],
            d["higher_oid"],
            d["central_name"],
            d["central_authority_id"],
            d["central_oid"],
            d["parent_name"],
            d["parent_authority_id"],
            d["parent_oid"],
            "是" if d["is_infrastructure"] else "否",
            d["infrastructure"],
            d["updated_notes"],
            d["property_name"],
            d["sub_property_name"],
            d["security_level"],
            d["type_name"],
            d["report_name"],
            d["report_authority_id"],
            d["report_oid"],
        ]
        for d in data
    ]
    byte_file = generate_file_with_table(
        file_type,
        "機關管理檢索結果",
        AUTHORITIES_HEADERS,
        table_data,
        username=user.username,
    )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(f"機關管理{file_type}")
        )
    }

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUTHORITIES_EXPORT,
        data={
            "keyword": keyword,
            "type_name": type_name,
            "security_level": security_level,
            "infrastructure": infrastructure,
            "is_infrastructure": is_infrastructure,
            "file_type": file_type,
        },
        extra_text="匯出成功",
    )
    return StreamingResponse(byte_file, headers=headers)


@router.post("/trigger/update", name="audit: trigger updated of authority")
async def trigger_authority_update(
    hasura_model_payload: HasuraModelPayload, _=Depends(auth_hasura_model)
):
    """trigger update: update data search"""
    if hasura_model_payload.event.data["new"]:
        authority = hasura_model_payload.event.data["new"]
        authority_id = authority["id"]
        highter_authority_id = authority["highter_authority_id"]
        central_authority_id = authority["central_authority_id"]
        parent_authority_id = authority["parent_authority_id"]
        report_authority_id = authority["report_authority_id"]
    ids = []
    if highter_authority_id:
        ids.append(highter_authority_id)
    if central_authority_id:
        ids.append(central_authority_id)
    if parent_authority_id:
        ids.append(parent_authority_id)
    if report_authority_id:
        ids.append(report_authority_id)
    # get authorities info
    async with get_gql_client() as c:
        results = await c.execute(
            "app/authorities/gql/get_authorities_by_ids.gql",
            {"ids": ids},
        )
        authorities = results["authorities"]
    authorities_mapping = {a["id"]: a for a in authorities}
    set_data = {
        "highter_name": (
            authorities_mapping[highter_authority_id]["authority_name"]
            if authorities_mapping.get(highter_authority_id)
            else None
        ),
        "higher_oid": (
            authorities_mapping[highter_authority_id]["authority_oid"]
            if authorities_mapping.get(highter_authority_id)
            else None
        ),
        "central_name": (
            authorities_mapping[central_authority_id]["authority_name"]
            if authorities_mapping.get(central_authority_id)
            else None
        ),
        "central_oid": (
            authorities_mapping[central_authority_id]["authority_oid"]
            if authorities_mapping.get(central_authority_id)
            else None
        ),
        "parent_name": (
            authorities_mapping[parent_authority_id]["authority_name"]
            if authorities_mapping.get(parent_authority_id)
            else None
        ),
        "parent_oid": (
            authorities_mapping[parent_authority_id]["authority_oid"]
            if authorities_mapping.get(parent_authority_id)
            else None
        ),
        "report_name": (
            authorities_mapping[report_authority_id]["authority_name"]
            if authorities_mapping.get(report_authority_id)
            else None
        ),
        "report_oid": (
            authorities_mapping[report_authority_id]["authority_oid"]
            if authorities_mapping.get(report_authority_id)
            else None
        ),
    }
    async with get_gql_client() as c:
        await c.execute(
            "app/authorities/gql/update_authority.gql",
            {"id": authority_id, "set_data": set_data},
        )
