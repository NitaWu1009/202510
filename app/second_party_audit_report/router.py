import json
import logging
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import MEDIA_DIR, SECOND_PARTY_AUDIT_REPORTS_DIR
from app.helper.auth import verify_hasura_token
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.user_service import get_user_by_id

from .schema import (
    AuditAuthorityOutput,
    AuditDimensionData,
    AuditedOrgData,
    DeleteOnsiteAuditFileResponse,
    GetAllAuditDetailsData,
    GetAllAuditDetailsResponse,
    GetCiDomainTypeOutput,
    GetSecondPartyAuditReportOutput,
    GetSecondPartyAuditReportResponse,
    HasuraDeleteOnsiteAuditFileReq,
    HasuraGetAllAuditDetailsReq,
    HasuraGetSecondPartyAuditReportReq,
    HasuraUpdateOnsiteAuditFileContentReq,
    ImprovementItemData,
    ImprovementScheduleData,
    OnsiteAuditFileOutput,
    ReportMainData,
    UpdateOnsiteAuditFileContentResponse,
    UpdateSubtablesResponse,
)
from .services.audit_details_service import (
    prepare_audit_dimensions_data,
    prepare_audited_orgs_data,
    prepare_improvement_items_data,
    prepare_improvement_schedules_data,
    sync_authorities_for_report,
    update_all_audit_details,
)
from .services.ocr_service import extract_text_from_pdf, validate_pdf_file

router = APIRouter()
logger = logging.getLogger(__name__)
security = HTTPBearer()


@router.post(
    "",
    name="second party audit report: edit and upload file",
    status_code=status.HTTP_201_CREATED,
    response_model=Detail,
)
async def edit_second_party_audit_report_with_upload(
    id: UUID = Form(...),
    is_second_party_audit: bool = Form(...),
    ci_domain_type: str = Form(None),
    audit_report_management_date: date = Form(None),
    audit_not_conducted_reason: str = Form(None),
    file: UploadFile = File(None),
    authority_ids: str = Form(None),
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """編輯第二方稽核報告（可上傳檔案，若有上傳則一併更新檔案）"""
    user = await check_user_perm(["second-party-audit-report-all-all"], credentials)
    try:
        if user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="admin 禁止編輯"
            )
        fname = None
        fpath = None

        ci_domain = None
        if ci_domain_type:
            try:
                ci_domain = json.loads(ci_domain_type)
            except Exception:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    detail="ci_domain_type 應為 JSON 陣列格式",
                )
        authority_id_list = None
        if authority_ids:
            try:
                authority_id_list = json.loads(authority_ids)
                if not isinstance(authority_id_list, list):
                    raise ValueError("authority_ids 應為 JSON 陣列格式")
            except Exception:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    detail="authority_ids 應為 JSON 陣列格式",
                )

        async with get_gql_client() as client:
            # 查報告本體 ID
            report_id_result = await client.execute(
                "app/second_party_audit_report_management/gql/get_second_party_audit_id.gql",
                {"id": str(id)},
            )
            report_info = report_id_result.get(
                "second_party_audit_report_management", []
            )
            if not report_info:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="找不到指定的第二方稽核報告"
                )
            report_id = report_info[0]["second_party_audit_report_id"]

            # 如果有上傳檔案，處理刪舊存新
            if file:

                # 查舊檔案
                existing = await client.execute(
                    "app/second_party_audit_report/gql/get_second_party_audit_file_path.gql",
                    {"id": str(report_id)},
                )
                old_file_path = existing.get("second_party_audit_report", [{}])[0].get(
                    "fpath"
                )
                if old_file_path:
                    old_full_path = SECOND_PARTY_AUDIT_REPORTS_DIR / old_file_path
                    if old_full_path.exists():
                        try:
                            old_full_path.unlink()
                            logger.info(f"已刪除舊檔案：{old_full_path}")
                        except Exception as e:
                            logger.warning(
                                f"無法刪除舊檔案：{old_full_path}, 錯誤：{e}"
                            )

                # 儲存新檔案
                storage_dir = SECOND_PARTY_AUDIT_REPORTS_DIR / str(id)
                storage_dir.mkdir(parents=True, exist_ok=True)
                saved_path = storage_dir / file.filename
                with open(saved_path, "wb") as f:
                    f.write(await file.read())

                fname = file.filename
                fpath = saved_path.relative_to(MEDIA_DIR).as_posix()

            # 更新報告內容
            update_variables = {
                "id": str(report_id),
                "is_second_party_audit": is_second_party_audit,
                "ci_domain_type": ci_domain,
                "audit_report_management_date": audit_report_management_date,
                "audit_authority_id": authority_id_list,
                "editor_id": user.id,
                "editor_type": user.type,
            }

            if not is_second_party_audit:
                update_variables["audit_not_conducted_reason"] = (
                    audit_not_conducted_reason or "未辦理第二方稽核"
                )

            if fname and fpath:
                update_variables["fname"] = fname
                update_variables["fpath"] = fpath

            await client.execute(
                "app/second_party_audit_report/gql/edit_second_party_audit_report.gql",
                update_variables,
            )

            # 如果提供了被稽核機關清單，同步稽核詳細資料
            if authority_id_list and is_second_party_audit:
                await sync_authorities_for_report(client, report_id, authority_id_list)

            # 如果 is_second_party_audit 為 false，更新 fill_status 為 true 和 last_submit_at
            if not is_second_party_audit:
                await client.execute(
                    "app/second_party_audit_report_management/gql/update_management_status.gql",
                    {
                        "id": str(id),
                        "fill_status": True,
                        "last_submit_at": datetime.now(timezone.utc).isoformat(),
                    },
                )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.SECOND_PARTY_EDIT,
            data={"username": user.username},
        )

        return Detail(detail="成功編輯第二方稽核報告")

    except HTTPException as e:
        logger.error(f"HTTPException: {e.detail}")
        raise e
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="編輯第二方稽核報告時發生錯誤",
        )


@router.get(
    "",
    name="second party audit report: get by id",
    status_code=status.HTTP_200_OK,
    response_model=GetSecondPartyAuditReportResponse,
)
async def get_second_party_audit_report(
    req: HasuraGetSecondPartyAuditReportReq,
    _: dict = Depends(verify_hasura_token),
):
    """取得第二方稽核報告"""
    try:
        input_data = req.input

        async with get_gql_client() as client:
            report_management_id = await client.execute(
                "app/second_party_audit_report_management/gql/get_second_party_audit_id.gql",
                {"id": str(input_data.id)},
            )
            report_management_data = report_management_id.get(
                "second_party_audit_report_management", []
            )

            if not report_management_data:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, "找不到指定的第二方稽核報告管理"
                )

            management_info = report_management_data[0]
            report_id = str(management_info["second_party_audit_report_id"])
            fill_status = management_info.get("fill_status")

            # 先取得基本報告資訊來獲取 audit_authority_id
            basic_result = await client.execute(
                "app/second_party_audit_report/gql/get_second_party_audit_report_by_id.gql",
                {"id": report_id, "authority_ids": []},
            )

            # 取得 audit_authority_id 後再次查詢包含 authorities 資訊
            report = basic_result.get("second_party_audit_report_by_pk")
            authority_ids = report.get("audit_authority_id") or [] if report else []

            result = await client.execute(
                "app/second_party_audit_report/gql/get_second_party_audit_report_by_id.gql",
                {"id": report_id, "authority_ids": authority_ids},
            )

        report = result.get("second_party_audit_report_by_pk")
        if not report:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "找不到指定的第二方稽核報告")

        phrase_map = {p["id"]: p["name"] for p in result.get("phrases", [])}

        ci_domain_type = [
            GetCiDomainTypeOutput(id=UUID(cid), name=phrase_map.get(cid, "未知領域"))
            for cid in report.get("ci_domain_type") or []
        ]

        # 處理稽核機關列表
        audit_authorities = None
        if report.get("audit_authority_id"):
            authorities_data = result.get("authorities", [])
            audit_authorities = [
                AuditAuthorityOutput(id=UUID(auth["id"]), name=auth["authority_name"])
                for auth in authorities_data
            ]

        data = GetSecondPartyAuditReportOutput(
            id=UUID(report["id"]),
            authority_name=report["authority_name"],
            central_name=report["central_name"],
            highter_name=report["highter_name"],
            type_name=report["type_name"],
            year=report["year"],
            is_second_party_audit=report["is_second_party_audit"],
            ci_domain_type=ci_domain_type,
            audit_report_management_date=report.get("audit_report_management_date"),
            audit_authority=audit_authorities,
            audit_not_conducted_reason=report.get("audit_not_conducted_reason"),
            file_path=report.get("fpath"),
            file_name=report.get("fname"),
            fill_status=fill_status,
        )

        return GetSecondPartyAuditReportResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="成功取得第二方稽核報告",
            timestamp=datetime.now(timezone.utc),
            data=data,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("取得第二方稽核報告失敗: %s", str(e))
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="取得第二方稽核報告時發生錯誤",
        )


@router.post(
    "/audit_details",
    name="second party audit report: update audit details",
    status_code=status.HTTP_200_OK,
    response_model=UpdateSubtablesResponse,
)
async def update_audit_details(
    management_id: str = Form(...),
    report_data: str = Form("{}"),  # 報告主表資料 (JSON 字串格式)
    audited_orgs: str = Form("[]"),  # JSON 字串格式
    improvement_items: str = Form("[]"),
    audit_dimensions: str = Form("[]"),
    improvement_schedules: str = Form("[]"),
    file_title: str = Form(""),  # 檔案標題，可以為空
    is_submit: bool = Form(False),  # 提交狀態：true=送出，false=草稿
    files: list[UploadFile] = File([]),  # 支援多檔案上傳
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    統一更新第二方稽核報告的詳細資料（支援檔案上傳）

    參數說明：
    - management_id: 稽核報告管理 ID
    - report_data: 報告主表資料 (JSON 字串)
    - audited_orgs: 受稽核非公務機關資料 (JSON 陣列)
    - improvement_items: 改善事項彙整資料 (JSON 陣列)
    - audit_dimensions: 稽核構面內容資料 (JSON 陣列)
    - improvement_schedules: 改善期程規劃資料 (JSON 陣列)
    - file_title: 檔案標題（字串，可選），所有上傳的檔案將使用此標題
    - is_submit: 提交狀態（true=送出，false=草稿）
    - files: 實地稽核檔案（僅支援 PDF 格式）

    檔案上傳說明：
    - 採用完全替換模式：每次上傳的 files 代表該報告的完整檔案集合
    - 現有檔案會被軟刪除，然後建立新的檔案記錄
    - 所有上傳的檔案將使用相同的 file_title，如果未提供或為空則使用檔案名稱（去除副檔名）作為標題
    - order_num 會依據上傳順序自動分配（1, 2, 3...）

    file_title 範例："內政部實地稽核報告"
    """
    user = await check_user_perm(["second-party-audit-report-all-all"], credentials)
    try:
        # 解析 JSON 字串為 Python 物件
        try:
            report_data_dict = json.loads(report_data) if report_data else {}
            audited_orgs_data = json.loads(audited_orgs) if audited_orgs else []
            improvement_items_data = (
                json.loads(improvement_items) if improvement_items else []
            )
            audit_dimensions_data = (
                json.loads(audit_dimensions) if audit_dimensions else []
            )
            improvement_schedules_data = (
                json.loads(improvement_schedules) if improvement_schedules else []
            )
            # file_title 現在是字串，不需要解析 JSON
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"JSON 格式錯誤: {str(e)}",
            )

        async with get_gql_client() as client:
            # 先查詢 management_id 對應的實際 report_id
            management_result = await client.execute(
                "app/second_party_audit_report_management/gql/get_second_party_audit_id.gql",
                {"id": management_id},
            )
            management_info = management_result.get(
                "second_party_audit_report_management", []
            )
            if not management_info:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="找不到指定的第二方稽核報告管理"
                )
            report_id = management_info[0]["second_party_audit_report_id"]

            # 處理檔案上傳 - 完全替換模式
            uploaded_files = []
            if files:
                # 先軟刪除所有現有的實地稽核檔案
                await client.execute(
                    "app/second_party_audit_report/gql/soft_delete_onsite_audit_files.gql",
                    {"report_id": report_id},
                )
                logger.info(f"已軟刪除報告 {report_id} 的所有現有實地稽核檔案")

                # 檢查檔案名稱重複
                file_names = [f.filename for f in files if f.filename]
                if len(file_names) != len(set(file_names)):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="上傳的檔案中存在重複的檔案名稱，請確保每個檔案名稱唯一",
                    )

                storage_dir = (
                    SECOND_PARTY_AUDIT_REPORTS_DIR
                    / management_id
                    / "onsite_audit_files"
                )
                storage_dir.mkdir(parents=True, exist_ok=True)

                for idx, file in enumerate(files):
                    if file.filename:
                        # 決定檔案標題：優先使用用戶提供的標題，否則使用檔案名稱（去除副檔名）
                        used_file_title = (
                            file_title.strip()
                            if file_title and file_title.strip()
                            else file.filename.rsplit(".", 1)[0]
                        )

                        # 讀取檔案內容
                        file_content = await file.read()

                        # 驗證 PDF 檔案
                        if not validate_pdf_file(file_content, file.filename):
                            raise HTTPException(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                detail=f"檔案 {file.filename} 不是有效的 PDF 檔案，實地稽核檔案只接受 PDF 格式",
                            )

                        # 儲存檔案
                        saved_path = storage_dir / file.filename
                        with open(saved_path, "wb") as f:
                            f.write(file_content)

                        # 進行 OCR 文字提取
                        extracted_content = await extract_text_from_pdf(saved_path)
                        logger.info(f"成功從 PDF 提取 {len(extracted_content)} 個字符")

                        # 記錄檔案資訊
                        file_info = {
                            "second_party_audit_report_id": report_id,
                            "title": used_file_title,
                            "fname": file.filename,
                            "fpath": saved_path.relative_to(MEDIA_DIR).as_posix(),
                            "order_num": idx + 1,
                            "content": extracted_content,
                            "is_deleted": False,
                        }
                        uploaded_files.append(file_info)
            # 轉換為 Pydantic 模型
            audited_orgs_models = [AuditedOrgData(**item) for item in audited_orgs_data]
            improvement_items_models = [
                ImprovementItemData(**item) for item in improvement_items_data
            ]
            audit_dimensions_models = [
                AuditDimensionData(**item) for item in audit_dimensions_data
            ]
            improvement_schedules_models = [
                ImprovementScheduleData(**item) for item in improvement_schedules_data
            ]

            # 準備資料
            audited_orgs_objects = prepare_audited_orgs_data(
                report_id, audited_orgs_models
            )
            improvement_items_objects = prepare_improvement_items_data(
                report_id, improvement_items_models
            )
            audit_dimensions_objects = prepare_audit_dimensions_data(
                report_id, audit_dimensions_models
            )
            improvement_schedules_objects = prepare_improvement_schedules_data(
                report_id, improvement_schedules_models
            )

            # 執行批量更新
            updated_counts = await update_all_audit_details(
                client,
                audited_orgs_objects,
                improvement_items_objects,
                audit_dimensions_objects,
                improvement_schedules_objects,
            )

            # 如果有上傳檔案，更新實地稽核檔案表
            if uploaded_files:
                await client.execute(
                    "app/second_party_audit_report/gql/create_onsite_audit_files.gql",
                    {"objects": uploaded_files},
                )
                updated_counts["onsite_audit_files"] = len(uploaded_files)

            # 更新報告主表資料
            if report_data_dict:
                report_update_data = {
                    "id": report_id,
                    **report_data_dict,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
                print(f"{report_data_dict=}")
                keys_to_remove = {"phone_number", "name", "email"}
                for k in report_update_data.keys() & keys_to_remove:
                    del report_update_data[k]
                    print(f"remove key {k}")
                await client.execute(
                    "app/second_party_audit_report/gql/update_report_main_data.gql",
                    report_update_data,
                )
                logger.info(f"已更新報告主表資料: {report_id}")

            # 更新管理表狀態
            management_update_data = {
                "id": management_id,
                "fill_date": datetime.now(timezone.utc).isoformat(),
            }

            if is_submit:
                # 送出狀態：更新填報狀態、送出時間
                management_update_data.update(
                    {
                        "fill_status": True,
                        "last_submit_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
                logger.info(f"報告已送出: {management_id}")
            else:
                # 草稿狀態：設定為未完成填報狀態
                management_update_data.update(
                    {
                        "fill_status": False,
                    }
                )
                logger.info(f"報告已儲存為草稿: {management_id}")

            await client.execute(
                "app/second_party_audit_report_management/gql/update_management_status.gql",
                management_update_data,
            )

            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.SECOND_PARTY_EDIT,
                data={"username": user.username},
            )

        return UpdateSubtablesResponse(
            system_msg_code=status.HTTP_204_NO_CONTENT,
            system_msg="成功更新稽核詳細資料",
            timestamp=datetime.now(timezone.utc),
            updated_counts=updated_counts,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("更新稽核詳細資料失敗: %s", str(e))
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新稽核詳細資料時發生錯誤",
        )


@router.get(
    "/audit_details",
    name="second party audit report: get all audit details",
    status_code=status.HTTP_200_OK,
    response_model=GetAllAuditDetailsResponse,
)
async def get_all_audit_details(
    req: HasuraGetAllAuditDetailsReq,
    _: dict = Depends(verify_hasura_token),
):
    """取得第二方稽核報告的所有詳細資料"""
    try:
        management_id = req.input.management_id

        async with get_gql_client() as client:
            # 先查詢 management_id 對應的實際 report_id
            management_result = await client.execute(
                "app/second_party_audit_report_management/gql/get_second_party_audit_id.gql",
                {"id": management_id},
            )
            management_info = management_result.get(
                "second_party_audit_report_management", []
            )
            if not management_info:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="找不到指定的第二方稽核報告管理"
                )
            report_id = management_info[0]["second_party_audit_report_id"]

            # 取得各種詳細資料
            audited_orgs_result = await client.execute(
                "app/second_party_audit_report/gql/get_nonpublic_orgs_by_report_id.gql",
                {"report_id": report_id},
            )

            improvement_items_result = await client.execute(
                "app/second_party_audit_report/gql/get_improvement_items_by_report_id.gql",
                {"report_id": report_id},
            )

            audit_dimensions_result = await client.execute(
                "app/second_party_audit_report/gql/get_audit_dimensions_by_report_id.gql",
                {"report_id": report_id},
            )

            improvement_schedules_result = await client.execute(
                "app/second_party_audit_report/gql/get_improvement_schedules_by_report_id.gql",
                {"report_id": report_id},
            )

            onsite_audit_files_result = await client.execute(
                "app/second_party_audit_report/gql/get_onsite_audit_files.gql",
                {"report_id": report_id},
            )

            report_main_data_result = await client.execute(
                "app/second_party_audit_report/gql/get_report_main_data_by_id.gql",
                {"report_id": report_id},
            )
            user = await get_user_by_id(
                report_main_data_result["second_party_audit_report_by_pk"].get(
                    "editor_id"
                )
            )

            report_main_data_result["second_party_audit_report_by_pk"]["name"] = (
                user.get("name")
            )
            report_main_data_result["second_party_audit_report_by_pk"]["email"] = (
                user.get("email")
            )
            report_main_data_result["second_party_audit_report_by_pk"][
                "phone_number"
            ] = user.get("phone_number")

        # 處理報告主表資料
        report_main_data = None
        if report_main_data_result.get("second_party_audit_report_by_pk"):
            main_data = report_main_data_result["second_party_audit_report_by_pk"]
            report_main_data = ReportMainData(
                legal_articles=main_data.get("legal_articles"),
                audit_method=main_data.get("audit_method"),
                total_nonpublic_org_count=main_data.get("total_nonpublic_org_count"),
                annual_target_audit_count=main_data.get("annual_target_audit_count"),
                expected_full_coverage_year=main_data.get(
                    "expected_full_coverage_year"
                ),
                onsite_audit_session_count=main_data.get("onsite_audit_session_count"),
                paper_review_reason=main_data.get("paper_review_reason"),
                paper_review_session_count=main_data.get("paper_review_session_count"),
                audit_selection_principle=main_data.get("audit_selection_principle"),
                updated_at=main_data.get("updated_at"),
                name=main_data.get("name"),
                email=main_data.get("email"),
                phone_number=main_data.get("phone_number"),
            )

        # 組織回應資料
        audit_details_data = GetAllAuditDetailsData(
            report_main_data=report_main_data,
            audited_organizations=audited_orgs_result.get(
                "second_party_audit_nonpublic_orgs", []
            ),
            improvement_items=improvement_items_result.get(
                "second_party_audit_improvement_summary", []
            ),
            audit_dimensions=audit_dimensions_result.get(
                "second_party_audit_contents", []
            ),
            improvement_schedules=improvement_schedules_result.get(
                "second_party_audit_improvement_schedule", []
            ),
            onsite_audit_files=onsite_audit_files_result.get(
                "second_party_audit_on_site_audit_file", []
            ),
        )

        return GetAllAuditDetailsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="成功取得稽核詳細資料",
            timestamp=datetime.now(timezone.utc),
            data=audit_details_data,
        )

    except Exception as e:
        logger.exception("取得稽核詳細資料失敗: %s", str(e))
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="取得稽核詳細資料時發生錯誤",
        )


@router.post(
    "/onsite_audit_file/update_content",
    name="second party audit report: update onsite audit file content",
    status_code=status.HTTP_200_OK,
    response_model=UpdateOnsiteAuditFileContentResponse,
)
async def update_onsite_audit_file_content(
    req: HasuraUpdateOnsiteAuditFileContentReq,
    _: dict = Depends(verify_hasura_token),
):
    """更新實地稽核檔案的內容"""
    try:
        input_data = req.input

        async with get_gql_client() as client:
            # 執行更新
            result = await client.execute(
                "app/second_party_audit_report/gql/update_onsite_audit_file_content.gql",
                {
                    "file_id": str(input_data.file_id),
                    "content": input_data.content,
                },
            )

            updated_file = result.get(
                "update_second_party_audit_on_site_audit_file_by_pk"
            )
            if not updated_file:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="找不到指定的實地稽核檔案"
                )

            # 轉換為輸出模型
            file_output = OnsiteAuditFileOutput(
                id=UUID(updated_file["id"]),
                title=updated_file["title"],
                fname=updated_file["fname"],
                fpath=updated_file["fpath"],
                order_num=updated_file["order_num"],
                content=updated_file["content"],
            )

            return UpdateOnsiteAuditFileContentResponse(
                system_msg_code=status.HTTP_204_NO_CONTENT,
                system_msg="成功更新實地稽核檔案內容",
                timestamp=datetime.now(timezone.utc),
                data=file_output,
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("更新實地稽核檔案內容失敗: %s", str(e))
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新實地稽核檔案內容時發生錯誤",
        )


@router.get(
    "/onsite_audit_file/{file_id}/download",
    name="second party audit report: download onsite audit file",
    status_code=status.HTTP_200_OK,
)
async def download_onsite_audit_file(
    file_id: str,
    _: dict = Depends(verify_token),
):
    """
    下載實地稽核PDF檔案

    參數說明：
    - file_id: 檔案ID (UUID)

    回傳：PDF檔案
    """
    try:
        # 驗證UUID格式
        try:
            UUID(file_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="檔案ID格式不正確，必須是有效的UUID",
            )

        async with get_gql_client() as client:
            # 查詢檔案資訊
            result = await client.execute(
                "app/second_party_audit_report/gql/get_onsite_audit_file_by_id.gql",
                {"file_id": file_id},
            )

            file_info = result.get("second_party_audit_on_site_audit_file_by_pk")
            if not file_info:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="找不到指定的實地稽核檔案"
                )

            # 檢查檔案是否已被刪除
            if file_info.get("is_deleted", False):
                raise HTTPException(status.HTTP_404_NOT_FOUND, detail="檔案已被刪除")

            # 構建檔案路徑
            file_path = SECOND_PARTY_AUDIT_REPORTS_DIR / file_info["fpath"]

            # 檢查檔案是否存在
            if not file_path.exists():
                logger.error(f"檔案不存在: {file_path}")
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="檔案不存在於伺服器上"
                )

            # 檢查檔案是否為PDF
            if not file_info["fname"].lower().endswith(".pdf"):
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, detail="只支援下載PDF檔案"
                )

            # 處理中文檔案名稱編碼問題
            filename = file_info["fname"]
            # 使用 RFC 5987 格式支援 UTF-8 編碼的檔案名稱
            encoded_filename = quote(filename, safe="")

            # 返回檔案回應
            return FileResponse(
                path=str(file_path),
                media_type="application/pdf",
                filename=filename,
                headers={
                    "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
                },
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("下載實地稽核檔案失敗: %s", str(e))
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="下載檔案時發生錯誤",
        )


@router.post(
    "/onsite_audit_file/delete",
    name="second party audit report: soft delete onsite audit file",
    status_code=status.HTTP_200_OK,
    response_model=DeleteOnsiteAuditFileResponse,
)
async def soft_delete_onsite_audit_file(
    req: HasuraDeleteOnsiteAuditFileReq,
    _: dict = Depends(verify_hasura_token),
):
    """軟刪除實地稽核檔案"""
    try:
        input_data = req.input

        async with get_gql_client() as client:
            # 執行軟刪除
            result = await client.execute(
                "app/second_party_audit_report/gql/soft_delete_single_onsite_audit_file.gql",
                {"file_id": str(input_data.file_id)},
            )

            updated_file = result.get(
                "update_second_party_audit_on_site_audit_file_by_pk"
            )
            if not updated_file:
                raise HTTPException(
                    status.HTTP_404_NOT_FOUND, detail="找不到指定的實地稽核檔案"
                )

            # 取得 report_id 用於重新排序
            report_id = updated_file["second_party_audit_report_id"]

            # 查詢同一個 report_id 下未被刪除的檔案，按 order_num 排序
            active_files_result = await client.execute(
                "app/second_party_audit_report/gql/get_active_onsite_audit_files_for_reorder.gql",
                {"report_id": report_id},
            )

            active_files = active_files_result.get(
                "second_party_audit_on_site_audit_file", []
            )

            # 重新分配 order_num (1, 2, 3, ...)
            if active_files:
                updates = []
                for index, file_info in enumerate(active_files):
                    new_order_num = index + 1
                    if file_info["order_num"] != new_order_num:
                        updates.append(
                            {
                                "where": {"id": {"_eq": file_info["id"]}},
                                "_set": {"order_num": new_order_num},
                            }
                        )

                # 如果有需要更新的檔案，執行批量更新
                if updates:
                    await client.execute(
                        "app/second_party_audit_report/gql/update_onsite_audit_files_order.gql",
                        {"updates": updates},
                    )
                    logger.info(
                        f"重新排序了 {len(updates)} 個檔案的 order_num，report_id: {report_id}"
                    )

            # 轉換為輸出模型
            file_output = OnsiteAuditFileOutput(
                id=UUID(updated_file["id"]),
                title=updated_file["title"],
                fname=updated_file["fname"],
                fpath=updated_file["fpath"],
                order_num=updated_file["order_num"],
                content=None,  # 軟刪除後不返回內容
            )

            return DeleteOnsiteAuditFileResponse(
                system_msg_code=status.HTTP_204_NO_CONTENT,
                system_msg="成功軟刪除實地稽核檔案",
                timestamp=datetime.now(timezone.utc),
                data=file_output,
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("軟刪除實地稽核檔案失敗: %s", str(e))
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="軟刪除實地稽核檔案時發生錯誤",
        )


@router.get(
    "/{id}/attachment/download",
    name="second party audit report: download attachment file",
)
async def download_file(
    id: UUID,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    await check_user_perm(["second-party-audit-report-all-all"], credentials)
    """下載附件"""
    # 取得第二方稽核實地稽核檔案 by report_id
    async with get_gql_client() as c:
        check_resp = await c.execute(
            "app/second_party_audit_report/gql/get_second_part_audit_report_fpath_fname_for_download.gql",
            {"report_id": str(id)},
        )

    second_party_audit_report = check_resp.get("second_party_audit_report")
    if not second_party_audit_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"第二方稽核報告沒有相關附件: {id}",
        )

    attachment = second_party_audit_report[0]
    fpath = MEDIA_DIR / attachment["fpath"]
    if not fpath.exists():
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=f"附件檔案不存在: {attachment['id']}",
        )

    file = open(fpath, mode="rb")

    # add watermark
    if Path(fpath).suffix == FileType.pdf:
        now = get_dt_now_with_tz()
        file = add_watermark_to_pdf(
            BytesIO(file.read()), f"{now.strftime('%Y-%m-%d %H:%M')}"
        )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(
            quote(attachment["fname"])
        )
    }
    # TODO logs
    return StreamingResponse(file, headers=headers)
