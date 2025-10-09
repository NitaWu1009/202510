import logging
from datetime import datetime, timedelta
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
from app.helper.auth import verify_hasura_token
from app.helper.code_generator import generate_secure_code, get_expiration_date
from app.helper.generate.file import get_media_type_for_file_type
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_events
from app.helper.utlis import get_current_year, get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.schema import Detail
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode
from app.utils.email_sender import send_email

from .next_observer_attachment import (
    AttachmentType,
    download_attachment,
    upload_attachment,
)
from .observer_excel import (
    create_next_observer_file,
    create_observer_file,
    create_selection_next_observer_file,
)
from .observer_graphql import (
    check_access_code_exists,
    export_next_observers,
    export_observers,
    export_selection_next_observers,
    get_next_observer_by_id,
    get_next_observers_by_year,
    get_observers_for_status_update,
    get_train_statuses,
    insert_next_observer_selected_access_code,
    insert_observer_inquiries_access_code,
    search_observers_by_year,
    update_observer_inquiry_access_code,
    update_observer_train_status,
    validate_and_import_next_observer_xlsx,
    validate_and_import_observer_csv,
)
from .recommendation import build_next_observer_sort_key, sort_observers_by_conditions
from .schema import (
    HasuraRecommendationReq,
    NextObserverExportRequest,
    NextObserverImportResult,
    ObserverExportRequest,
    ObserverImportResult,
    SeletionNextObserverExportRequest,
    SendInquiryMailInput,
    SendSelectionMailInput,
)

logger = logging.getLogger(__name__)

router = APIRouter()

security = HTTPBearer()


@router.post(
    "/recommendations",
    name="observer: ai recommendations",
    status_code=status.HTTP_200_OK,
    response_model=Detail,
)
async def mark_recommendations_observers(
    req: HasuraRecommendationReq,
    _: dict = Depends(verify_token),
    __: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """AI觀察員推薦"""
    user = await check_user_perm(["observer-management-all-all"], credentials)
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
            "app/observer/gql/get_next_observers_for_recommendation.gql",
            {"where": query},
        )
        next_observers = results["next_observers"]
    if not next_observers:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.OBSERVER_MANAGEMENT_AI_RECOMMENDATION,
            data={**arg.model_dump()},
            extra_text="該年度目前無任何匹配的觀察員",
        )
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "該年度目前無任何匹配的觀察員")

    next_observers = await sort_observers_by_conditions(
        next_observers, build_next_observer_sort_key
    )
    update_data = []
    num = arg.num
    if num >= len(next_observers):
        num = len(next_observers) - 1
    for ob in next_observers[:num]:
        update_data.append(
            {
                "where": {"id": {"_eq": ob["id"]}},
                "_set": {"is_ai_recommend": True, "is_selected": True},
            }
        )

    async with get_gql_client() as c:
        await c.execute(
            "app/observer/gql/update_recommendation_status.gql",
            {"updates": update_data},
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.OBSERVER_MANAGEMENT_AI_RECOMMENDATION,
        data={**arg.model_dump(), "update_data": update_data},
        extra_text="AI標記成功",
    )
    return Detail(detail="AI標記成功")


@router.post(
    "/{next_observer_id}/{type}/{year}/upload",
    name="observer: upload attachment",
    response_model=Detail,
)
async def upload_observer_attachment(
    next_observer_id: UUID,
    type: AttachmentType,
    year: int,
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """上傳觀察員的個資同意書或保密切結書"""
    await check_user_perm(
        ["observer-management-all-all", "observer-management-read-download"],
        credentials,
    )
    await upload_attachment(next_observer_id, type, year, file, credentials)
    return Detail(detail="上傳成功")


@router.get(
    "/{next_observer_id}/{type}/{year}/download",
    name="observer: download attachment",
)
async def download_observer_attachment(
    next_observer_id: UUID,
    type: AttachmentType,
    year: int,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """下載觀察員的個資同意書或保密切結書"""

    await check_user_perm(
        ["observer-management-all-all", "observer-management-read-download"],
        credentials,
    )
    return await download_attachment(next_observer_id, type, year, credentials)


@router.post(
    "/send/recommender_inquiries",
    name="observer: send recommender_inquiries",
)
async def send_recommender_inquiries(
    request: SendInquiryMailInput,
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """根據年份搜尋觀察員列表，發送觀察員推薦信"""
    # 驗證權限 (如果需要的話)
    await check_user_perm(["observer-management-all-all"], credentials)

    # 直接從observer資料表獲取符合條件的觀察員列表
    observers = await search_observers_by_year(request.year)
    sent_mails = []
    next_year = get_current_year() + 1

    # 取得信件範本
    mail_detail = await get_mail_detail(next_year, MailType.recommend_observer)
    async with get_gql_client() as c:
        results = await c.execute(
            "app/observer/gql/get_observer_inquirie_by_year.gql",
            {"year": next_year},
        )
        exists_observer_inquiries = results["recommender_inquiries"]
    for observer in observers:
        # Generate secure unique code
        code = generate_secure_code()
        recommender_inquiries_id = uuid4()

        # Check if code already exists (extra safety measure)
        while await check_access_code_exists(code):
            # If code already exists, generate a new one
            code = generate_secure_code()

        # Insert into inquiry_access_code table
        expired_at = get_expiration_date(days=7)  # 設定7天後過期

        # Access email through the observer sub-object
        email = observer["email"]
        if email in sent_mails:
            continue
        # Prepare email parameters
        is_sent = await send_email(
            recipient=email,
            subject=mail_detail.topic,
            subject_params={"year": next_year - 1911},
            db_content=mail_detail.content,
            template_params=fill_callback_url(
                {
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "link_recommend_observer": "",
                    "year": {"year": next_year - 1911},
                }
            ),
        )
        if not is_sent:
            continue

        sent_mails.append(email)
        exists_observer_ids = {
            exists_observer_inquirie["pre_observer_id"]: exists_observer_inquirie[
                "is_replied"
            ]
            for exists_observer_inquirie in exists_observer_inquiries
        }
        if observer["id"] in exists_observer_ids.keys():
            if exists_observer_ids[observer["id"]]:
                continue
            for exists_observer_inquiry in exists_observer_inquiries:
                if exists_observer_inquiry["pre_observer_id"] == observer["id"]:
                    recommender_inquiries_id = exists_observer_inquiry[
                        "inquiry_access_codes"
                    ][0]["id"]
            sent_mails.append(email)
            await update_observer_inquiry_access_code(
                recommender_inquiries_id, code, expired_at
            )
            continue

        sent_mails.append(email)
        await insert_observer_inquiries_access_code(
            recommender_inquiries_id=recommender_inquiries_id,
            code=code,
            expired_at=expired_at,
            next_year=next_year,
            obsever_id=observer["id"],
            updated_by=user.username,
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.OBSERVER_RECOMMENDER_INQUIRES,
        data={
            "year": request.year,
            "sent_ids": [observer["id"] for observer in observers],
        },
        extra_text="發送給前次觀察員",
    )
    return Detail(detail="觀察員推薦信發送成功")


@router.post(
    "/send/recommender_inquiries/authority",
    name="observer: send authority recommender_inquiries",
)
async def send_authority_recommender_inquiries(
    user: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """發送機關推薦觀察員詢問郵件"""
    # 驗證權限 (如果需要的話)
    await check_user_perm(["observer-management-all-all"], credentials)

    # 從機關資料表取出 need_send_recommend_observer 為 True 的機關
    authorities = await get_authorities_recommender(RecommenderType.observer)

    next_year = get_current_year() + 1
    # 取得信件範本
    mail_detail = await get_mail_detail(next_year, MailType.recommend_observer)
    async with get_gql_client() as c:
        results = await c.execute(
            "app/observer/gql/get_observer_inquirie_by_year.gql",
            {"year": next_year},
        )
        exists_observer_inquiries = results["recommender_inquiries"]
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

        # Access email through the observer sub-object
        email = authority["email"]

        # Send email with the access code
        is_sent = await send_email(
            recipient=email,
            subject=mail_detail.topic,
            subject_params={"year": next_year - 1911},
            db_content=mail_detail.content,
            template_params=fill_callback_url(
                {
                    "access_code": code,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "link_recommend_observer": "",
                }
            ),
        )

        if not is_sent:
            continue
        # 更新 code 重新寄信
        if authority["id"] in [
            exists_observer_inquirie["authority_id"]
            for exists_observer_inquirie in exists_observer_inquiries
        ]:
            for exists_observer_inquiry in exists_observer_inquiries:
                if exists_observer_inquiry["authority_id"] == authority["id"]:
                    recommender_inquiries_id = exists_observer_inquiry[
                        "inquiry_access_codes"
                    ][0]["id"]
            await update_observer_inquiry_access_code(
                recommender_inquiries_id, code, expired_at
            )
            continue
        await insert_authority_inquiries_access_code(
            recommender_inquiries_id=recommender_inquiries_id,
            authority_id=authority["id"],
            code=code,
            expired_at=expired_at,
            updated_by=user.username,
            next_year=next_year,
            recommender_type=RecommenderType.observer,
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.OBSERVER_RECOMMENDER_INQUIRES,
        data={
            "sent_ids": [authority["id"] for authority in authorities],
        },
        extra_text="發送給機關",
    )
    return Detail(detail="觀察員推薦信發送成功")


@router.post(
    "/send/selections",
    name="observer: send selection mails",
)
async def send_selections_mails(
    request: SendSelectionMailInput,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """寄送是/否入選通知信"""
    user = await check_user_perm(["observer-management-all-all"], credentials)
    next_year = get_current_year() + 1
    # 取得信件範本
    mail_detail = await get_mail_detail(next_year, MailType.observer_notification)
    nda_privacy_paths = await get_nda_privacy_consent_paths(
        next_year, NdaPrivacyType.observer
    )
    if request.next_observer_id:
        next_observer = await get_next_observer_by_id(request.next_observer_id)
        next_observers = [next_observer]
    elif request.year:
        if next_year not in [next_year - 1, next_year]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="僅能發送今年及明年的年份（西元）",
            )
        next_observers = await get_next_observers_by_year(request.year)
    else:
        next_observers = await get_next_observers_by_year(next_year)

    sent_emails = []
    for next_observer in next_observers:
        # 初始化結果列表

        # 避免重複發送郵件
        email = next_observer["email"]

        # 寄送入選通知信
        if not next_observer["is_selected"]:
            continue
        code = generate_secure_code()
        # Check if code already exists (extra safety measure)
        while await check_access_code_exists(code):
            # If code already exists, generate a new one
            code = generate_secure_code()
        # Insert into inquiry_access_code table
        expired_at = get_expiration_date(days=7)  # 設定7天後過期
        is_sent = await send_email(
            recipient=email,
            subject=mail_detail.topic,
            subject_params={"year": next_year - 1911},
            db_content=mail_detail.content,
            template_params=fill_callback_url(
                {
                    "observer_name": next_observer["name"],
                    "access_code": code,
                    "verification_url": request.redirect_url,
                    "expired_date": expired_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "link_query_observer": "",
                }
            ),
            attachment_paths=nda_privacy_paths,
        )

        if not is_sent:
            continue
        sent_emails.append(email)

        await insert_next_observer_selected_access_code(
            next_observer_id=next_observer["id"],
            code=code,
            expired_at=expired_at,
        )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.OBSERVER_SELECTION_MULTI,
        data={
            "sent_ids": [next_observer["id"] for next_observer in next_observers],
        },
        extra_text="發送給機關",
    )
    return Detail(detail="觀察員通知信發送成功")


@router.post(
    "/trigger/check_train_status",
    name="observer: check and update training status",
)
async def check_train_status(
    _=Depends(auth_hasura_events),
):
    """檢查並自動更新觀察員訓練狀態

    針對訓練狀態更新時間超過一年，且狀態不是「完訓」或「未通過」的觀察員，
    將「見習」升級為「實習」，「實習」升級為「完訓」。
    """
    try:
        # 計算一年前的時間
        one_year_ago = datetime.now() - timedelta(days=365)

        # 獲取需要更新的觀察員清單
        observers = await get_observers_for_status_update(one_year_ago)

        if not observers:
            return {
                "status_code": 200,
                "detail": "沒有需要更新訓練狀態的觀察員",
                "updated_count": 0,
            }

        # 獲取訓練狀態列表
        train_statuses = await get_train_statuses()

        # 建立訓練狀態值對應的ID字典
        status_map = {status["value"]: status["id"] for status in train_statuses}

        # 追蹤更新數量
        updated_count = 0
        updated_observers = []

        # 處理每個觀察員
        for observer in observers:
            current_status = observer.get("observer_train_status", {}).get("value", "")

            # 根據當前狀態決定新狀態
            new_status_id = None
            if current_status == "見習":
                new_status_id = status_map.get("實習")
            elif current_status == "實習":
                new_status_id = status_map.get("完訓")

            # 如果找到對應的新狀態，則更新
            if new_status_id:
                updated_observer = await update_observer_train_status(
                    observer_id=UUID(observer["id"]),
                    train_status_id=UUID(new_status_id),
                )
                updated_count += 1
                updated_observers.append(
                    {
                        "id": observer["id"],
                        "old_status": current_status,
                        "new_status": updated_observer.get(
                            "observer_train_status", {}
                        ).get("value", ""),
                    }
                )

        return {
            "status_code": 200,
            "detail": f"成功更新 {updated_count} 位觀察員的訓練狀態",
            "updated_count": updated_count,
            "updated_observers": updated_observers,
        }

    except Exception as e:
        logger.error(f"檢查並更新觀察員訓練狀態時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="檢查並更新觀察員訓練狀態失敗",
        )


@router.post(
    "/export",
    name="observer: export observers",
)
async def export_observers_data(
    request: ObserverExportRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """匯出觀察員資料為 Excel 檔案"""

    # 驗證權限
    user = await check_user_perm(["observer-management-all-all"], credentials)

    # 獲取篩選條件和檔案類型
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
    if request.begin_year:
        query.update({"begin_year": {"_eq": request.begin_year}})

    # 取得觀察員資料
    observers = await export_observers(query)

    # 如果沒有資料，則返回404
    if not observers or len(observers) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="沒有找到符合條件的觀察員"
        )

    # 取得請求的用戶名稱，用於 PDF 浮水印
    username = user.username if user else ""

    # 建立指定格式檔案
    file_buffer = create_observer_file(observers, file_type, username)

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"觀察員資料庫-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.OBSERVER_EXPORT,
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
    name="observer: export next observers data to excel",
)
async def export_next_observer_data(
    request: NextObserverExportRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> StreamingResponse:
    """
    匯出年度觀察員資料

    根據篩選條件匯出年度觀察員資料到 Excel 檔案
    """
    # 驗證權限
    user = await check_user_perm(["observer-management-all-all"], credentials)
    query = {
        "is_selected": {"_eq": True},
        "is_agree": {"_eq": True},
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
    if request.year:
        query.update({"year": {"_eq": request.year}})

    # 查詢資料
    next_observers = await export_next_observers(query)

    if not next_observers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="沒有找到符合條件的年度觀察員",
        )

    # 取得請求的用戶名稱，用於 PDF 浮水印
    username = user.username if user else ""

    # 創建指定格式檔案 (使用專為 next_observers 資料表設計的函數)
    file_buffer = create_next_observer_file(next_observers, file_type, username)

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"年度觀察員-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    # file_buffer 已經是 BytesIO 對象，所以可以直接傳遞
    return StreamingResponse(
        file_buffer,
        media_type=media_type,
        headers=headers,
    )


@router.post(
    "/selection/export",
    name="observer: export selection next observers data to excel",
)
async def export_selection_next_observer_data(
    request: SeletionNextObserverExportRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> StreamingResponse:
    """
    匯出遴選觀察員資料

    根據篩選條件匯出遴選觀察員資料到 Excel 檔案
    """
    # 驗證權限
    user = await check_user_perm(["observer-management-all-all"], credentials)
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

    if request.is_selected:
        query.update({"is_selected": {"_eq": request.is_selected}})

    if request.dimension_id:
        query.update({"dimension_id": {"_eq": request.dimension_id}})
    if request.year:
        query.update({"year": {"_eq": request.year}})

    # 查詢資料
    selection_next_observers = await export_selection_next_observers(query)

    if not selection_next_observers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="沒有找到符合條件的遴選觀察員",
        )

    # 取得請求的用戶名稱，用於 PDF 浮水印
    username = user.username if user else ""
    # 創建指定格式檔案 (使用專為 next_observers 資料表設計的函數)
    file_buffer = create_selection_next_observer_file(
        selection_next_observers, file_type, username
    )

    # 設定檔案名稱和副檔名
    timestamp = get_dt_now_with_tz().strftime("%Y-%m-%d-%H-%M-%S")
    file_extension = str(file_type).replace(".", "")  # 移除點號
    file_name = f"遴選觀察員-{timestamp}.{file_extension}"

    # 設定適當的 Content-Disposition 標頭
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{quote(file_name)}"
    }

    # 根據檔案類型設定適當的媒體類型
    media_type = get_media_type_for_file_type(file_type)

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.OBSERVER_SELECTION_EXPORT,
        data={**request.model_dump()},
    )
    # file_buffer 已經是 BytesIO 對象，所以可以直接傳遞
    return StreamingResponse(
        file_buffer,
        media_type=media_type,
        headers=headers,
    )


@router.post(
    "/import",
    name="observer: import observers from XLSX",
    response_model=ObserverImportResult,
)
async def import_observers_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入觀察員資料

    將 XLSX 檔案中的觀察員資料匯入資料庫，並回傳匯入結果

    Returns:
        匯入結果，包含成功匯入的觀察員數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # 驗證權限
    user = await check_user_perm(["observer-management-all-all"], credentials)
    user.username

    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="匯入失敗：檔案格式錯誤，請上傳 XLSX 檔案",
        )

    try:
        try:
            contents = await file.read()
            result = await validate_and_import_observer_csv(contents)
        except HTTPException:
            raise
        except Exception as e:
            await insert_logs_to_db(
                user_id=user.id,
                user_name=user.username,
                log_code=LogCode.OBSERVER_IMPORT,
                extra_text=f"匯入失敗：讀取 Excel 檔案失敗：{str(e)}",
            )
            raise HTTPException(
                status_code=400, detail=f"匯入失敗：讀取 Excel 檔案失敗：{str(e)}"
            )

        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.OBSERVER_IMPORT,
            data={"import_result": result},
        )
        return ObserverImportResult(
            imported_count=result["imported_count"],
            total_rows=result["total_rows"],
            error_rows=result["error_rows"],
        )
    except UnicodeDecodeError:
        # 如果不是 UTF-8 編碼，則回傳 400 錯誤
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.OBSERVER_IMPORT,
            extra_text="匯入失敗：檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="匯入失敗：檔案編碼必須為 UTF-8，請確認您的 XLSX 檔案已正確編碼",
        )
    except HTTPException:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.OBSERVER_IMPORT,
            extra_text="匯入失敗",
        )
        raise
    except Exception as e:
        logger.error(f"Error importing observers from XLSX: {e}")
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.OBSERVER_IMPORT,
            extra_text=f"錯誤訊息: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )


@router.post(
    "/next/import",
    name="observer: import next observers from XLSX",
    response_model=NextObserverImportResult,
)
async def import_next_observers_from_xlsx(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    從 XLSX 檔案匯入年度觀察員資料

    將 XLSX 檔案中的年度觀察員資料匯入資料庫，並回傳匯入結果

    XLSX 檔案必須包含以下欄位：
    - 年度: 年份 (必填)
    - 機關名稱: 機關名稱 (必填)
    - 上級機關: 上級機關名稱 (必填)
    - 中央目的事業主管機關: 中央目的事業主管機關名稱 (必填)
    - 姓名: 觀察員姓名 (必填)
    - 職稱: 職稱 (必填)
    - 聯絡電話: 電話號碼 (必填)
    - E-mail: 電子郵件 (必填)
    - 資安專職人員: 是否為資安專職人員，值為"是"或其他 (必填)
    - 主辦/協辦資安業務: 業務類別 (必填)
    - 主辦/協辦資安業務年資: 年資數字 (必填)
    - 資安稽核經驗年資: 年資數字 (必填)
    - 持有證照: 證照名稱，可多筆，以逗號分隔 (選填)
    - 擬參與之稽核構面: 構面名稱 (必填)
    - 是否入選: 預設為"否" (選填)

    Returns:
        匯入結果，包含成功匯入的年度觀察員數量、XLSX 檔案中的總行數與匯入失敗的行數與錯誤訊息
    """
    # TODO 調整包含欄位

    user = await check_user_perm(["observer-management-all-all"], credentials)
    username = user.username
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="檔案格式錯誤，請上傳 XLSX 檔案",
        )
    try:

        try:
            contents = await file.read()
            result = await validate_and_import_next_observer_xlsx(contents, username)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=400, detail=f"讀取 Excel 檔案失敗：{str(e)}"
            )

        return NextObserverImportResult(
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
        logger.error(f"Error importing next observers from CSV: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"錯誤訊息: {str(e)}",
        )
