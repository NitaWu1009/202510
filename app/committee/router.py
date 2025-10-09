import logging
from urllib.parse import quote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.audit_email.resources import (
    fill_callback_url,
    get_mail_detail,
    get_nda_privacy_consent_paths,
)
from app.audit_email.schema import MailType, NdaPrivacyType
from app.authorities.resources import (
    get_authorities_recommender,
    insert_authority_inquiries_access_code,
)
from app.authorities.schema import RecommenderType
from app.committee.committee_excel import (
    create_committee_file,
    create_next_committee_file,
)
from app.committee.committee_graphql import (
    check_access_code_exists,
    export_committees,
    export_next_committees,
    get_next_committee_by_id,
    get_next_committee_by_year,
    insert_committee_inquiries_access_code,
    insert_next_committee_selected_access_code,
    search_committees_by_year,
    validate_and_import_committee_xlsx,
    validate_and_import_next_committee_xlsx,
)
from app.committee.next_committee_attachment import (
    download_next_attachment,
    upload_next_attachment,
)
from app.committee.schema import (
    AttachmentType,
    CommitteeExportRequest,
    CommitteeImportResult,
    Detail,
    NextCommitteeExportRequest,
    NextCommitteeImportResult,
    SendInquiryMailInput,
    SendSelectionMailInput,
)
from app.helper.auth import verify_hasura_token
from app.helper.code_generator import generate_secure_code, get_expiration_date
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_current_year, get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.email_sender import send_email

from .recommendation import (
    build_next_committee_sort_key,
    build_old_committee_sort_key,
    sort_committees_by_conditions,
)
from .schema import HasuraRecommendationReq

logger = logging.getLogger(__name__)

router = APIRouter()

security = HTTPBearer()


@router.post(
    "/next/{next_committee_id}/{type}/{audit_year}/upload",
    name="committee: upload next committee attachment",
    response_model=Detail,
)
async def upload_next_committee_attachment(
    next_committee_id: UUID,
    type: AttachmentType,
    audit_year: int,
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """上傳下屆委員的個資同意書或保密切結書"""
    user = await check_user_perm(
        ["committee-management-all-all", "committee-management-update-upload"],
        credentials,
    )

    log_code = LogCode.COMMITTEE_PRIVACY_CONSENT_UPLOAD
    if type == AttachmentType.NDA:
        log_code = LogCode.COMMITTEE_NDA_UPLOAD
    if user.type == "otp":
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=log_code,
            user_role=user.role,
            data={
                "next_committee_id": next_committee_id,
                "type": type,
                "audit_year": audit_year,
            },
        )
    else:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=log_code,
            data={
                "next_committee_id": next_committee_id,
                "type": type,
                "audit_year": audit_year,
            },
        )
    await upload_next_attachment(next_committee_id, type, audit_year, file, credentials)
    return Detail(detail="上傳成功")


@router.get(
    "/next/{next_committee_id}/{type}/{audit_year}/download",
    name="committee: download next committee attachment",
)
async def download_next_committee_attachment(
    next_committee_id: UUID,
    type: AttachmentType,
    audit_year: int,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載下屆委員的個資同意書或保密切結書"""
    user = await check_user_perm(
        ["committee-management-all-all", "committee-management-read-download"],
        credentials,
    )
    log_code = LogCode.COMMITTEE_PRIVACY_CONSENT_DOWNLOAD
    if type == AttachmentType.NDA:
        log_code = LogCode.COMMITTEE_NDA_DOWNLOAD
    if user.type == "otp":
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=log_code,
            user_role=user.role,
            data={
                "next_committee_id": next_committee_id,
                "type": type,
                "audit_year": audit_year,
            },
        )
    else:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=log_code,
            data={
                "next_committee_id": next_committee_id,
                "type": type,
                "audit_year": audit_year,
            },
        )

    return await download_next_attachment(
        next_committee_id, type, audit_year, credentials
    )


@router.post(
    "/recommendations",
    name="committee: ai recommendations",
    status_code=status.HTTP_200_OK,
    response_model=Detail,
)
async def mark_recommendations_committees(
    req: HasuraRecommendationReq,
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """AI稽核委員推薦"""

    user = await check_user_perm(
        ["committee-management-all-all"],
        credentials,
    )
    arg = req.input
    next_year = get_current_year() + 1
    query = {"is_deleted": {"_eq": False}, "year": {"_eq": next_year}}
    if arg.keyword:
        query.update({"name": {"_ilike": f"%{arg.keyword}%"}})
    if arg.ci_domain:
        pass
    if arg.dimension_ids:
        query.update({"dimension_id": {"_in": arg.dimension_ids}})

    async with get_gql_client() as c:
        results = await c.execute(
            "app/committee/gql/get_next_committees_for_recommendation.gql",
            {"where": query},
        )
        next_committees = results["next_committees"]
    if not next_committees:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.COMMITTEE_MANAGEMENT_AI_RECOMMENDATION,
            data={**req.input.model_dump()},
            extra_text="該年度目前無任何匹配的稽核委員",
        )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "該年度目前無任何匹配的稽核委員"
        )
    new_next_committees, old_next_committees = [], []
    for next_committee in next_committees:
        if next_committee["committee_id"]:
            old_next_committees.append(next_committee)
        else:
            new_next_committees.append(next_committee)

    new_next_committees = await sort_committees_by_conditions(
        new_next_committees, build_next_committee_sort_key
    )
    old_next_committees = await sort_committees_by_conditions(
        old_next_committees, build_old_committee_sort_key
    )
    new_num = (arg.num + 1) // 2
    old_num = arg.num // 2
    # 更新 AI 推薦欄位
    update_data = []
    if old_num >= len(old_next_committees):
        old_num = len(old_next_committees) - 1
        new_num += arg.num // 2 - old_num
    for comm in old_next_committees[:old_num]:
        update_data.append(
            {
                "where": {"id": {"_eq": comm["id"]}},
                "_set": {"is_ai_recommend": True, "is_selected": True},
            }
        )
    if new_num >= len(new_next_committees):
        new_num = len(new_next_committees) - 1
    for comm in new_next_committees[:new_num]:
        update_data.append(
            {
                "where": {"id": {"_eq": comm["id"]}},
                "_set": {"is_ai_recommend": True, "is_selected": True},
            }
        )

    async with get_gql_client() as c:
        await c.execute(
            "app/committee/gql/update_recommendation_status.gql",
            {"updates": update_data},
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.COMMITTEE_MANAGEMENT_AI_RECOMMENDATION,
        data={**req.input.model_dump(), "update_data": update_data},
        extra_text="AI標記成功",
    )
    return Detail(detail="AI標記成功")


@router.post(
    "/send/recommender_inquiries",
    name="committee: send recommender_inquiries",
)
async def send_recommender_inquiries(
    request: SendInquiryMailInput,
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """根據年份搜尋委員列表並發送詢問郵件"""
    # 驗證權限 (如果需要的話)
    await check_user_perm(
        ["committee-management-all-all"], credentials
    )  # 取消註解如果需要權限驗證

    # 直接從committee資料表獲取符合條件的委員列表
    next_committees = await search_committees_by_year(request.year)

    sent_mails = []
    next_year = get_current_year() + 1
    # 取得信件範本
    mail_detail = await get_mail_detail(
        next_year, MailType.send_committee_recommendation
    )
    for committee in next_committees:
        # Generate secure unique code
        code = generate_secure_code()
        recommender_inquiries_id = uuid4()
        # Check if code already exists (extra safety measure)
        while await check_access_code_exists(code):
            # If code already exists, generate a new one
            code = generate_secure_code()

        # Insert into inquiry_access_code table
        expired_at = get_expiration_date(days=7)  # 設定7天後過期

        # Access email through the committee sub-object
        email = committee["email"]

        # Send email with the access code
        is_sent = await send_email(
            recipient=email,
            subject=mail_detail.topic,
            db_content=mail_detail.content,
            template_params=fill_callback_url(
                {
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "link_recommend_member": "",
                }
            ),
        )

        if not is_sent:
            continue
        sent_mails.append(email)
        # TODO 更新 code 重新寄信

        await insert_committee_inquiries_access_code(
            recommender_inquiries_id=recommender_inquiries_id,
            committee_id=committee["id"],
            code=code,
            expired_at=expired_at,
            updated_by=user.username,
            next_year=next_year,
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.COMMITTEE_RECOMMENDER_INQUIRES,
        data={
            "year": request.year,
            "sent_ids": [committee["id"] for committee in next_committees],
        },
        extra_text="發送給前次委員",
    )
    return Detail(detail="委員推薦信發送成功")


@router.post(
    "/send/recommender_inquiries/authority",
    name="committee: send authority recommender_inquiries",
)
async def send_authority_recommender_inquiries(
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """發送機關推薦委員詢問郵件"""
    # 驗證權限 (如果需要的話)
    user = await check_user_perm(["committee-management-all-all"], credentials)

    # 從機關資料表取出 need_send_recommend_committee 為 True 的機關
    authorities = await get_authorities_recommender(RecommenderType.committee)

    sent_mails = []
    next_year = get_current_year() + 1
    # 取得信件範本
    mail_detail = await get_mail_detail(
        next_year, MailType.send_committee_recommendation
    )
    for authority in authorities:
        # Generate secure unique code
        code = generate_secure_code()
        recommender_inquiries_id = uuid4()
        # Check if code already exists (extra safety measure)
        while await check_access_code_exists(code):
            # If code already exists, generate a new one
            code = generate_secure_code()

        # Insert into inquiry_access_code table
        expired_at = get_expiration_date(days=7)  # 設定7天後過期

        # Access email through the committee sub-object
        email = authority["email"]

        # Send email with the access code
        is_sent = await send_email(
            recipient=email,
            subject=mail_detail.topic,
            db_content=mail_detail.content,
            template_params=fill_callback_url(
                {
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "link_recommend_member": "",
                }
            ),
        )

        if not is_sent:
            continue
        sent_mails.append(email)
        # TODO 更新 code 重新寄信

        await insert_authority_inquiries_access_code(
            recommender_inquiries_id=recommender_inquiries_id,
            authority_id=authority["id"],
            code=code,
            expired_at=expired_at,
            updated_by=user.username,
            next_year=next_year,
            recommender_type=RecommenderType.committee,
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.COMMITTEE_RECOMMENDER_INQUIRES,
        data={
            "sent_ids": [authority["id"] for authority in authorities],
        },
        extra_text="發送給機關",
    )
    return Detail(detail="委員推薦信發送成功")


@router.post(
    "/send/selections",
    name="committee: send selection mails",
)
async def send_selections_mails(
    request: SendSelectionMailInput,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """寄入選通知信"""
    user = await check_user_perm(["committee-management-all-all"], credentials)
    next_year = get_current_year() + 1
    # 取得信件範本
    mail_detail = await get_mail_detail(
        next_year, MailType.committee_intent_notification
    )
    nda_privacy_paths = await get_nda_privacy_consent_paths(
        next_year, NdaPrivacyType.observer
    )
    if request.next_committee_id:
        log_code = LogCode.COMMITTEE_SELECTION
        next_committee = await get_next_committee_by_id(request.next_committee_id)
        next_committees = [next_committee]
    elif request.year:
        log_code = LogCode.COMMITTEE_SELECTION_MULTI
        if next_year not in [next_year - 1, next_year]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="僅能發送今年及明年的年份（西元）",
            )
        next_committees = await get_next_committee_by_year(request.year)
    else:
        next_committees = await get_next_committee_by_year(next_year)

    sent_emails = []

    # 處理每個推薦委員
    for next_committee in next_committees:

        if not next_committee["is_selected"]:
            continue
        # 準備郵件參數
        email = next_committee["email"]
        # 避免重複發送郵件
        if email in sent_emails:
            continue
        code = generate_secure_code()
        # Check if code already exists (extra safety measure)
        while await check_access_code_exists(code):
            # If code already exists, generate a new one
            code = generate_secure_code()
        # Insert into inquiry_access_code table
        expired_at = get_expiration_date(days=7)  # 設定7天後過期
        # 寄送入選通知信
        is_sent = await send_email(
            recipient=email,
            subject=mail_detail.topic,
            db_content=mail_detail.content,
            template_params=fill_callback_url(
                {
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "link_query_member": "",
                }
            ),
            attachment_paths=nda_privacy_paths,
        )

        if not is_sent:
            continue
        sent_emails.append(email)
        await insert_next_committee_selected_access_code(
            next_committee_id=next_committee["id"],
            code=code,
            expired_at=expired_at,
        )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=log_code,
        data={
            "sent_ids": [next_committee["id"] for next_committee in next_committees],
        },
    )
    return Detail(detail="稽核委員意願調查發送成功")


@router.post(
    "/export",
    name="committee: export committees",
)
async def export_committees_data(
    request: CommitteeExportRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出稽核委員資料為 Excel 檔案"""

    # 驗證權限
    user = await check_user_perm(["committee-management-all-all"], credentials)

    query = {
        "is_deleted": {"_eq": False},
    }
    # 獲取篩選條件和檔案類型
    file_type = request.file_type  # 從請求中獲取檔案類型
    if request.keyword:
        query.update(
            {
                "_or": [
                    {"name": {"_iregex": request.keyword}},
                    {"email": {"_iregex": request.keyword}},
                    {"job_title": {"_iregex": request.keyword}},
                ]
            }
        )
    if request.authority_id:
        query.update({"authority_id": {"_eq": request.authority_id}})

    authority_query = {}
    if request.central_oid:
        authority_query.update({"central_oid": {"_eq": request.central_oid}})
    if request.higher_oid:
        authority_query.update({"higher_oid": {"_eq": request.higher_oid}})
    if authority_query:
        query.update({"authority": authority_query})
    if request.dimension_id:
        query.update({"dimension_id": {"_eq": request.dimension_id}})

    # 取得稽核委員資料
    committees = await export_committees(query)

    # 如果沒有資料，則返回404
    if not committees or len(committees) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="沒有找到符合條件的稽核委員"
        )

    # 取得請求的用戶名稱，用於 PDF 浮水印
    username = user.username if user else ""

    # 建立指定格式檔案
    file_buffer = create_committee_file(committees, file_type, username)

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"稽核委員資料庫-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.COMMITTEE_EXPORT,
        data={**request.model_dump()},
    )
    # 回傳檔案
    return StreamingResponse(
        file_buffer,
        media_type=media_type,
        headers=headers,
    )


@router.post(
    "/next/export",
    name="committee: export next committees",
)
async def export_next_committees_data(
    request: NextCommitteeExportRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出年度稽核委員資料為 Excel 檔案"""

    # 驗證權限
    user = await check_user_perm(["committee-management-all-all"], credentials)

    query = {
        "is_deleted": {"_eq": False},
        "is_selected": {"_eq": True},
        "is_agree": {"_eq": True},
    }
    # 獲取篩選條件和檔案類型
    file_type = request.file_type  # 從請求中獲取檔案類型
    if request.keyword:
        query.update(
            {
                "_or": [
                    {"name": {"_iregex": request.keyword}},
                    {"email": {"_iregex": request.keyword}},
                    {"job_title": {"_iregex": request.keyword}},
                ]
            }
        )
    if request.authority_id:
        query.update({"authority_id": {"_eq": request.authority_id}})

    authority_query = {}
    if request.central_oid:
        authority_query.update({"central_oid": {"_eq": request.central_oid}})
    if request.higher_oid:
        authority_query.update({"higher_oid": {"_eq": request.higher_oid}})
    if authority_query:
        query.update({"authority": authority_query})
    if request.dimension_id:
        query.update({"dimension_id": {"_eq": request.dimension_id}})
    if request.year:
        query.update({"year": {"_eq": request.year}})

    # 取得年度稽核委員資料
    next_committees = await export_next_committees(query)

    # 如果沒有資料，則返回404
    if not next_committees or len(next_committees) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="沒有找到符合條件的年度稽核委員",
        )

    # 取得請求的用戶名稱，用於 PDF 浮水印
    username = user.username if user else ""

    # 建立指定格式檔案
    file_buffer = create_next_committee_file(next_committees, file_type, username)

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"年度稽核委員資料庫-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    # 回傳檔案
    return StreamingResponse(
        file_buffer,
        media_type=media_type,
        headers=headers,
    )


@router.post(
    "/next/import/csv",
    name="committee: import next committee csv",
)
async def import_next_committee_csv(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯入年度稽核委員 CSV 檔案"""

    # 讀取檔案內容
    contents = await file.read()

    # 呼叫 GraphQL 函數進行匯入
    result = await validate_and_import_next_committee_xlsx(contents, True)

    return result


@router.post(
    "/import",
    name="committee: import committees from XLSX",
    response_model=CommitteeImportResult,
)
async def import_committees_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入稽核委員資料

    將 XLSX 檔案中的稽核委員資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位：
    - 機關名稱: 機關名稱 (必填)
    - 上級機關: 上級機關名稱 (必填)
    - 中央目的事業主管機關: 中央目的事業主管機關名稱 (必填)
    - 姓名: 稽核委員姓名 (必填)
    - 聯絡電話: 電話號碼 (必填)
    - 手機號碼: 手機號碼
    - E-mail: 電子郵件 (必填)
    - 構面: 構面名稱 (必填)
    - 分類: 分類名稱 (必填)
    - 職稱: 職稱
    - 專長領域: 專長領域描述
    - 稽核特殊表現: 特殊表現描述
    - 備註: 備註
    - 車牌: 車牌號碼
    - 葷素: 飲食偏好
    - 衣服尺寸: 衣服尺寸
    - 郵寄地址: 郵寄地址
    - 戶籍地址: 戶籍地址
    - 銀行帳戶: 銀行帳戶資訊
    - 領隊: 是否為領隊，值為"是"或其他

    Returns:
        匯入結果，包含成功匯入的稽核委員數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # 驗證權限
    user = await check_user_perm(["committee-management-all-all"], credentials)

    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        try:
            contents = await file.read()
            result = await validate_and_import_committee_xlsx(contents)
        except HTTPException:
            raise
        except Exception as e:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.COMMITTEE_IMPORT,
                extra_text=f"讀取 Excel 檔案失敗：{str(e)}",
            )
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.COMMITTEE_IMPORT,
            data={"import_result": result},
        )
        return CommitteeImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.COMMITTEE_IMPORT,
            extra_text="檔案編碼必須為 UTF-8，請確認您的 CSV 檔案已正確編碼",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案編碼必須為 UTF-8，請確認您的 CSV 檔案已正確編碼",
        )
    except HTTPException:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.COMMITTEE_IMPORT,
            extra_text="匯入失敗",
        )
        raise
    except Exception as e:
        logger.error(f"Error importing committees from CSV: {e}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.COMMITTEE_IMPORT,
            extra_text=f"錯誤訊息: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )


@router.post(
    "/next/import",
    name="committee: import next committees from XLSX",
    response_model=NextCommitteeImportResult,
)
async def import_next_committees_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入年度稽核委員資料

    將 XLSX 檔案中的年度稽核委員資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位：
    - 年度: 年份 (必填)
    - 機關名稱: 機關名稱 (必填)
    - 上級機關: 上級機關名稱 (必填)
    - 中央目的事業主管機關: 中央目的事業主管機關名稱 (必填)
    - 姓名: 稽核委員姓名 (必填)
    - 聯絡電話: 電話號碼 (必填)
    - E-mail: 電子郵件 (必填)
    - 構面: 構面名稱 (必填)
    - 分類: 分類名稱 (必填)
    - 職稱: 職稱 (必填)
    - 專長領域: 專長領域描述
    - 稽核特殊表現: 特殊表現描述
    - 備註: 備註
    - 車牌: 車牌號碼
    - 葷素: 飲食偏好
    - 銀行帳戶: 銀行帳戶資訊
    - 意願: 是否有意願，值為"是"或其他
    - AI推薦: 是否為AI推薦，值為"是"或其他
    - 入選: 是否入選，值為"是"或其他

    Returns:
        匯入結果，包含成功匯入的年度稽核委員數量、CSV 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # TODO 調整包含欄位
    # 驗證權限
    user = await check_user_perm(["committee-management-all-all"], credentials)
    username = user.username
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        try:
            contents = await file.read()
            result = await validate_and_import_next_committee_xlsx(contents, username)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        return NextCommitteeImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error importing next committees from XLSX: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )
