from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import SAMPLE_FILES_DIR
from app.oidc.auth import check_user_perm

from .schema import SAMPLE_FILE_PATH_MAPPING, SampleFileCategory

router = APIRouter()
security = HTTPBearer()


@router.get("/{category}", summary="下載指定類別的範例檔案")
async def download_sample_file(
    category: SampleFileCategory,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    filename = f"{category}_sample.xlsx"
    if category in [SampleFileCategory.committee, SampleFileCategory.next_committee]:
        await check_user_perm(["committee-management-all-all"], credentials)
    if category in [SampleFileCategory.observer, SampleFileCategory.next_observer]:
        await check_user_perm(["observer-management-all-all"], credentials)
    if category == SampleFileCategory.audit_session:
        await check_user_perm(["audit-session-management-all-all"], credentials)
    if category == SampleFileCategory.user:
        await check_user_perm(["user-management-all-all"], credentials)
    if category == SampleFileCategory.annual_defense_rank:
        await check_user_perm(["dashboard-all-all"], credentials)
    if category == SampleFileCategory.audit_content_category_status:
        await check_user_perm(["audit-statistic-generator-all-all"], credentials)
    if category == SampleFileCategory.second_party_audit_report_management:
        await check_user_perm(
            ["second-party-audit-report-management-all-all"], credentials
        )
    if category == SampleFileCategory.cyber_attack_defense_exercise_management:
        await check_user_perm(
            ["cyber-attack-defense-exercise-management-all-all"], credentials
        )
    if category == SampleFileCategory.social_engineering_exercise_management:
        await check_user_perm(
            ["social-engineering-exercise-management-all-all"], credentials
        )
    if category == SampleFileCategory.data_search:
        await check_user_perm(["data-search-all-all"], credentials)
    if category in [SampleFileCategory.audit, SampleFileCategory.audit_faq]:
        await check_user_perm(["audit-all-all"], credentials)
    if category in [
        SampleFileCategory.onsite_audit_score_sheet,
        SampleFileCategory.notify_auditee,
        SampleFileCategory.industry_control_onsite_audit_score_sheet,
    ]:
        await check_user_perm(["audit-session-fill-all-all"], credentials)
    sub_path = SAMPLE_FILE_PATH_MAPPING[category]
    path = Path(SAMPLE_FILES_DIR).joinpath(sub_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="找不到該類別的範例檔案")
    media_type = "application/octet-stream"
    if sub_path.endswith(".xlsx"):
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif sub_path.endswith(".zip"):
        media_type = "application/zip"
    filename = f"{category}範例{path.suffix}"
    return FileResponse(
        path=path,
        filename=filename,
        media_type=media_type,
    )
