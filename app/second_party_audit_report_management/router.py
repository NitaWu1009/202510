import logging
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.generate.schema import FileType
from app.helper.graphql.client import get_gql_client
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.cronjob_service import (
    create_second_party_report_reminder_mail_schedule_job,
)

from .schema import (
    CreateSecondPartyAuditReportsResponse,
    DeleteSecondPartyAuditReportsResponse,
    HasuraCreateSecondPartyAuditReportsReq,
    HasuraDeleteSecondPartyAuditReportsReq,
    PostDeleteSecondPartyAuditReportsInput,
    PostSecondPartyAuditReportsInput,
    SecondPartyAuditReportImportResult,
)
from .services import (
    export_second_party_audit_report_management,
    validate_and_import_second_party_audit_report_xlsx,
)

router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


@router.post(
    "",
    name="second party audit report management:create second party audit reports management",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateSecondPartyAuditReportsResponse,
)
async def create_second_party_audit_reports_management(
    req: HasuraCreateSecondPartyAuditReportsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CreateSecondPartyAuditReportsResponse:
    """建立第二方稽核報告管理"""
    user = await check_user_perm(
        ["second-party-audit-report-management-all-all"], credentials
    )
    try:
        input_data = PostSecondPartyAuditReportsInput.model_validate(req.input)

        if not input_data.authority_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="請提供至少一個 authority_id",
            )

        async with get_gql_client() as client:
            # 查詢機關資料
            result = await client.execute(
                "app/second_party_audit_report_management/gql/get_authorities.gql",
                {"authority_ids": input_data.authority_ids},
            )

            authorities = result.get("authorities", [])
            if not authorities:
                raise HTTPException(status_code=404, detail="找不到符合的機關資料")

            now = datetime.now(timezone.utc)
            year = now.year

            seen = set()
            create_report_objects = []
            management_objects = []

            for authority in authorities:
                key = (authority["id"], year)
                if key in seen:
                    continue
                seen.add(key)

                # 預先建立稽核報告（含報告用欄位）
                report_data = {
                    "authority_name": authority["authority_name"],
                    "central_name": authority["central_name"],
                    "highter_name": authority["highter_name"],
                    "type_name": authority["type_name"],
                    "year": year,
                    "is_second_party_audit": True,
                }
                create_report_objects.append(report_data)

            # 建立稽核報告
            create_report_result = await client.execute(
                "app/second_party_audit_report/gql/create_second_party_audit_report.gql",
                {"objects": create_report_objects},
            )

            inserted_reports = create_report_result["insert_second_party_audit_report"][
                "returning"
            ]

            # 轉換為管理資料表內容
            for report, authority in zip(inserted_reports, authorities):
                management_objects.append(
                    {
                        "authority_id": authority["id"],
                        "authority_name": authority["authority_name"],
                        "type_name": authority["type_name"],
                        "fill_start_date": input_data.fill_start_date,
                        "fill_end_date": input_data.fill_end_date,
                        "year": year,
                        "second_party_audit_report_id": report["id"],
                    }
                )

            # 建立管理資料
            result = await client.execute(
                "app/second_party_audit_report_management/gql/create_second_party_audit_report_management.gql",
                {"objects": management_objects},
            )

        created_items = result["insert_second_party_audit_report_management"][
            "returning"
        ]

        # 建立稽催信 job
        for item in created_items:
            fill_end_date = item.get("fill_end_date")
            id = item.get("id")

            await create_second_party_report_reminder_mail_schedule_job(
                resource_id=id, calculate_date=fill_end_date, payload={}
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SECOND_PARTY_MANAGEMENT_ADD,
            data={"username": user.username},
        )

        return CreateSecondPartyAuditReportsResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg=f"成功建立 {len(created_items)} 筆稽核管理資料",
            timestamp=datetime.now(timezone.utc),
        )

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.exception("建立第二方稽核報告管理失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="建立第二方稽核報告管理失敗",
        )


@router.delete(
    "",
    name="second party audit report management:delete second party audit reports management",
    status_code=status.HTTP_201_CREATED,
    response_model=DeleteSecondPartyAuditReportsResponse,
)
async def delete_second_party_audit_reports_management(
    req: HasuraDeleteSecondPartyAuditReportsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> DeleteSecondPartyAuditReportsResponse:
    """刪除第二方稽核報告管理及報告"""
    user = await check_user_perm(
        ["second-party-audit-report-management-all-all"], credentials
    )
    try:
        input_data = PostDeleteSecondPartyAuditReportsInput.model_validate(req.input)

        if not input_data.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="請提供稽核報告管理 ID"
            )

        async with get_gql_client() as client:
            # 第一步：查出 report_id
            res = await client.execute(
                "app/second_party_audit_report_management/gql/get_second_party_audit_report_id_by_management_id.gql",
                {"id": str(input_data.id)},
            )
            report_id = res.get("second_party_audit_report_management_by_pk", {}).get(
                "second_party_audit_report_id"
            )

            # 第二步：刪除管理表
            result = await client.execute(
                "app/second_party_audit_report_management/gql/delete_second_party_audit_report_management.gql",
                {"id": str(input_data.id)},
            )
            deleted_count = result["update_second_party_audit_report_management"][
                "affected_rows"
            ]

            # 第三步：軟刪除報告及所有相關子表資料
            if report_id:
                await client.execute(
                    "app/second_party_audit_report/gql/delete_all_related_data.gql",
                    {"report_id": report_id},
                )
                logger.info(f"已軟刪除報告 {report_id} 及其所有相關子表資料")

            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.SECOND_PARTY_MANAGEMENT_DELETE,
                data={"username": user.username},
            )

        return CreateSecondPartyAuditReportsResponse(
            system_msg_code=status.HTTP_201_CREATED,
            system_msg=f"成功刪除 {deleted_count} 筆稽核管理資料",
            timestamp=datetime.now(timezone.utc),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("刪除第二方稽核報告管理失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="刪除第二方稽核報告管理失敗",
        )


@router.post(
    "/import",
    name="second party audit report management: import from XLSX",
    response_model=SecondPartyAuditReportImportResult,
)
async def import_second_party_audit_reports_from_xlsx(
    file: UploadFile = File(...),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入第二方稽核報告管理

    將 XLSX 檔案中的第二方稽核報告管理資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位，標示「必填」者不可為空值：
    - ID：系統用勿刪，若為新增資料則為空白
    - 稽核日期：必填，民國年格式(如:1140101)
    - 機關名稱：必填
    - 填寫日期-起：必填，民國年格式(如:1140101)
    - 填寫日期-迄：必填，民國年格式(如:1140630)
    - 寄信時間：非必填，格式如:1140407 1300
    - 填寫狀態：非必填，已完成/填寫中
    - 審核狀態：非必填
    - 最後送審時間：非必填，格式如:1140402 1350
    - 逾期：非必填
    - 刪除：要刪除輸入Y

    Returns:
        匯入結果，包含成功匯入的資料數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    user = await check_user_perm(
        ["second-party-audit-report-management-all-all"], credentials
    )
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        contents = await file.read()
        result = await validate_and_import_second_party_audit_report_xlsx(
            contents, user.username
        )

        if result["error_rows"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=SecondPartyAuditReportImportResult(
                    imported_count=result["imported_count"],
                    total_rows=result["total_rows"],
                    error_rows=result["error_rows"],
                ).model_dump(),
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SECOND_PARTY_MANAGEMENT_IMPORT,
            data={"username": user.username},
        )

        return SecondPartyAuditReportImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("匯入第二方稽核報告管理失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯入失敗: {str(e)}",
        )


@router.get(
    "/export",
    name="second party audit report management: export to various formats",
)
async def export_second_party_audit_reports(
    file_type: FileType = FileType.xlsx,
    year: int = None,
    authority_name: str = None,
    type_name: str = None,
    mail_sent: bool = None,
    fill_status: bool = None,
    overdue: bool = None,
    keyword: str = None,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    匯出第二方稽核報告管理資料為各種格式檔案

    Args:
        file_type: 匯出檔案格式 (xlsx, csv, pdf, docx, odt, ods)
        year: 要匯出的年度，不指定則匯出所有年度
        authority_name: 機關名稱篩選
        type_name: 機關別篩選
        mail_sent: 是否已寄信篩選
        fill_status: 填寫狀態篩選
        overdue: 逾期狀態篩選
        keyword: 關鍵字模糊搜尋（搜尋機關名稱、機關別等欄位）

    Returns:
        指定格式檔案的串流回應
    """
    user = await check_user_perm(
        ["second-party-audit-report-management-all-all"], credentials
    )
    try:
        file_buffer = await export_second_party_audit_report_management(
            year=year,
            authority_name=authority_name,
            type_name=type_name,
            mail_sent=mail_sent,
            fill_status=fill_status,
            overdue=overdue,
            keyword=keyword,
            file_type=file_type,
        )

        # 產生檔案名稱
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"第二方稽核報告管理_{timestamp}{file_type.value}"
        encoded_filename = quote(filename)

        # 取得對應的媒體類型
        media_type = get_media_type_for_file_type(file_type)

        headers = {
            "Content-Disposition": f"attachment; filename={encoded_filename}",
            "Content-Type": media_type,
        }

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SECOND_PARTY_MANAGEMENT_EXPORT,
            data={"username": user.username},
        )

        return StreamingResponse(
            iter([file_buffer.getvalue()]),
            media_type=media_type,
            headers=headers,
        )

    except Exception as e:
        logger.exception("匯出第二方稽核報告管理失敗: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"匯出失敗: {str(e)}",
        )
