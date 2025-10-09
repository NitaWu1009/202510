import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload
from app.oidc.auth import check_user_perm
from app.utils.user_service import get_all_user

from .schema import (
    AuditReporterGeneratorItemAuditCode,
    AuditReportGeneratorItem,
    AuditReportGeneratorItems,
    AuditReportGeneratorItemsResponse,
    AuditReportGeneratorListItem,
    AuditReportGroupByDimension,
    AuditReportGroupByDimensionResponse,
    CreateAuditReportGeneratorResponse,
    DimensionResult,
    GetAuditCodeFromAiResponse,
    GroupedAuditReportGeneratorItems,
    HasuraGetAuditCodeFromAiReq,
    HasuraGetAuditReportGeneratorItemsBySessionIdReq,
    HasuraGetAuditReportGeneratorReq,
    HasuraPostAuditReportGeneratorItemsReq,
    HasuraPutAuditReportGeneratorItemsReq,
    PutAuditReportGeneratorResponse,
    SortAuditReportGeneratorResponse,
)
from .service.audit_report_generator_service import (
    check_audit_report_generator_item_status,
    create_audit_report_generator_service,
    get_audit_report_generator_items_service,
    update_audit_reporter_generator_is_editable,
)
from .service.get_audit_code_ai_answer import get_audit_code_ai_answer

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)


@router.post(
    "/trigger/create",
    name="audit report generator:trigger create audit report generator",
    status_code=status.HTTP_201_CREATED,
)
async def trigger_create_audit_report_generator(
    hasura_model_payload: HasuraModelPayload,
    _=Depends(auth_hasura_model),
):
    """處理 Hasura 事件，當 該場次的所有委員都填寫完 稽核發現 時，觸發 trigger_audit_report_generator_create 的事件
    並創建相應的 audit_report_generator

    處理 Hasura 事件，當 audit_session 的 committees_review_opinion_fill_status 被更新時觸發，將 onsite_audit_document資料，copy一份至audit_report_generator。
    1. 利用 `audit_session_id`查詢get_prepare_audit_report_generator_service，列出所有整理好格式要copy的資料。
    2. 將回傳的資料格式，透過upsert_audit_report_generator_service copy至audit_report_generator。
    Args:
        hasura_model_payload (HasuraModelPayload): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Raises:
        HTTPException: 如果處理過程中發生處理稽核報告產制失敗，則logger.error印出錯誤訊息。
    """
    try:
        committees_review_opinion_fill_status = hasura_model_payload.event.data["new"][
            "committees_review_opinion_fill_status"
        ]
        is_tech_inspection = hasura_model_payload.event.data["new"][
            "is_tech_inspection "
        ]
        if committees_review_opinion_fill_status and is_tech_inspection:
            await create_audit_report_generator_service(
                audit_session_id=hasura_model_payload.event.data["new"]["id"],
            )
    except Exception as e:
        logger.error(f"處理稽核報告產制時發生錯誤: {e}")


@router.get(
    "/items",
    name="audit report generator: get audit report generator items",
    status_code=status.HTTP_200_OK,
    response_model=AuditReportGroupByDimensionResponse,
)
async def get_audit_report_generator_items(
    req: HasuraGetAuditReportGeneratorItemsBySessionIdReq,
    _: dict = Depends(verify_hasura_token),
) -> AuditReportGroupByDimensionResponse:
    """列出稽核報告產製項目，並依照構面名稱分組"""
    try:
        session_id = req.input.session_id

        audit_report_generator_items = await get_audit_report_generator_items_service(
            audit_session_id=session_id
        )

        # 取得構面資料
        async with get_gql_client() as client:
            dimension_result_resp = await client.execute(
                "app/audit_report_generator/gql/get_dimensions.gql", {}
            )
            dimension_result = DimensionResult(**dimension_result_resp)

        # 分組: 根據 dimension_id 對應出構面名稱
        dimension_map = {str(d.id): d.name for d in dimension_result.phrases}
        grouped_dict: dict[str, list[AuditReportGeneratorItem]] = {}
        user_objs = await get_all_user()
        for item in audit_report_generator_items:
            dimension_key = str(item["dimension_id"]) if item["dimension_id"] else None
            item["editor_name"] = None
            if item.get("editor_id"):
                item["editor_name"] = user_objs.get(
                    item.get("editor_id"), "未知使用者"
                ).get("nickname")
            dimension_name = dimension_map.get(dimension_key, "未分類")
            grouped_dict.setdefault(dimension_name, []).append(item)

        # 包裝為 GroupedAuditReportGeneratorItems 結構
        grouped_data = [
            AuditReportGroupByDimension(
                dimension_name=dim_name,
                items=sorted(
                    items,
                    key=lambda x: (
                        x.get("order_num") if x.get("order_num") is not None else 0
                    ),
                ),
            )
            for dim_name, items in grouped_dict.items()
        ]

        return AuditReportGroupByDimensionResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢稽核報告產製項目成功",
            timestamp=datetime.now(timezone.utc),
            data=GroupedAuditReportGeneratorItems(groups=grouped_data),
        )

    except Exception as e:
        logger.exception(f"查詢稽核報告產製項目失敗: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="查詢稽核報告產製項目失敗",
        )


@router.get(
    "",
    name="audit report generator: get audit report generator",
    status_code=status.HTTP_200_OK,
    response_model=AuditReportGeneratorItemsResponse,
)
async def get_audit_report_generator(
    req: HasuraGetAuditReportGeneratorReq,
    _: dict = Depends(verify_hasura_token),
) -> AuditReportGeneratorItemsResponse:
    """
    列出稽核報告產製
    Args:
        req (ListAuditReportGeneratorReq): 包含查詢條件的請求模型
        _: dict: 驗證 Hasura Token 的依賴項
    Returns:
        AuditReportGeneratorItemsResponse: 包含稽核報告產製列表的回應模型
    Raises:
        HTTPException: 如果查詢過程中發生錯誤，將返回 500 狀態碼。
        HTTPException: 如果頁碼超出範圍，將返回 400 狀態碼。
    """

    try:
        input_data = req.input
        page_size = input_data.page_size
        page = input_data.page

        offset = (page - 1) * page_size
        order_by = (
            [{input_data.sort_by: input_data.sort_order}]
            if input_data.sort_by and input_data.sort_order
            else []
        )

        async with get_gql_client() as client:
            gql_result = await client.execute(
                "app/audit_report_generator/gql/get_audit_report_generator.gql",
                {
                    "limit": page_size,
                    "offset": offset,
                    "order_by": order_by,
                },
            )

        total = gql_result["audit_sessions_aggregate"]["aggregate"]["count"]
        total_pages = max((total + page_size - 1) // page_size, 1)

        if page > total_pages:
            raise HTTPException(
                status_code=400,
                detail=f"頁碼超出範圍，目前最多為 {total_pages} 頁",
            )

        items = []
        for item in gql_result["audit_sessions"]:
            authority = item.get("authority") or {}
            auditor = item.get("auditor") or {}

            items.append(
                AuditReportGeneratorListItem(
                    id=item["id"],
                    on_site_audit_date=item["on_site_audit_date"],
                    authority_name=authority.get("authority_name"),
                    highter_name=authority.get("highter_name"),
                    central_name=authority.get("central_name"),
                    auditor_name=auditor.get("name"),
                    security_level=authority.get("security_level"),
                    property_name=authority.get("property_name"),
                    sub_property_name=authority.get("sub_property_name"),
                    is_industry_control=item["is_industry_control"],
                    is_tech_inspection=item["is_tech_inspection"],
                    is_report_view=item["is_report_view"],
                )
            )

        return AuditReportGeneratorItemsResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="查詢成功",
            data=AuditReportGeneratorItems(
                total=total,
                total_pages=total_pages,
                current_page=page,
                items=items,
            ),
        )
    except HTTPException:
        raise  # 直接拋出 HTTP 錯誤，不包住
    except Exception:
        logger.exception("查詢稽核報告產製失敗")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="查詢稽核報告產製失敗",
        )


@router.post(
    "",
    name="audit report generator: create audit report generator",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateAuditReportGeneratorResponse,
)
async def create_audit_report_generator(
    req: HasuraPostAuditReportGeneratorItemsReq,
    _: dict = Depends(verify_hasura_token),
) -> CreateAuditReportGeneratorResponse:
    """更新多筆稽核報告產製項目，並更新場次 is_report_view"""

    try:
        items = req.input.items
        if not items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="請提供至少一個稽核報告產製項目",
            )

        # 驗證所有項目都屬於同一個 audit_session_id
        session_ids = {item.audit_session_id for item in items}
        if len(session_ids) != 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="所有項目必須屬於同一個稽核場次",
            )
        audit_session_id = session_ids.pop()

        # 整理成 GQL 需要的格式
        gql_objects = [item.model_dump(exclude_none=True) for item in items]

        async with get_gql_client() as client:
            # 1. 插入多筆稽核報告產製項目
            await client.execute(
                "app/audit_report_generator/gql/update_audit_report_generator_items.gql",
                {"objects": gql_objects},
            )

            # 2. 更新稽核場次的 is_report_view = true
            await client.execute(
                "app/audit_report_generator/gql/update_audit_report_generator_in_session.gql",
                {"audit_session_id": str(audit_session_id)},
            )

        return CreateAuditReportGeneratorResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="更新稽核報告產製項目成功，且場次狀態已更新",
            timestamp=datetime.now(timezone.utc),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("建立稽核報告產製項目失敗" + str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="建立稽核報告產製項目失敗",
        )


@router.put(
    "",
    name="audit report generator: update audit report generator is editable",
    status_code=status.HTTP_201_CREATED,
    response_model=PutAuditReportGeneratorResponse,
)
async def update_audit_report_generator_is_editable(
    req: HasuraPutAuditReportGeneratorItemsReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> PutAuditReportGeneratorResponse:
    """點選編輯稽核報告產製項目，確認是否有人正在編輯"""

    try:
        user = await check_user_perm(["audit-report-generator-all-all"], credentials)

        id = req.input.id
        order_num = req.input.order_num
        is_editable = req.input.is_editable
        kick_out = req.input.kick_out
        is_hiding = req.input.is_hiding
        corrections_content = req.input.corrections_content
        audit_code = req.input.audit_code

        audit_data = await check_audit_report_generator_item_status(id)

        if not kick_out:
            if not is_editable:
                if not audit_data.get("is_editable"):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="該稽核報告產製項目已被其他人編輯",
                    )
            else:
                if audit_data.get("editor_id") != user.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="只能取消自己編輯的稽核報告產製項目",
                    )

        if kick_out:
            editable = True
        elif is_editable is not None:
            editable = is_editable
        else:
            editable = audit_data.get("is_editable")
        # 補齊其他欄位的預設值
        update_obj = {
            "id": id,
            "is_editable": editable,
            "editor_id": None if (kick_out or is_editable) else user.id,
            "editor_type": (
                None
                if (kick_out or is_editable)
                else ("super_user" if user.is_admin else "committee")
            ),
            "audit_session_id": audit_data.get("audit_session_id"),
            "audit_form_type": audit_data.get("audit_form_type"),
            "corrections_content": (
                audit_data.get("corrections_content")
                if corrections_content is None
                else corrections_content
            ),
            "order_num": (
                audit_data.get("order_num") if order_num is None else order_num
            ),
            "audit_code": (
                audit_data.get("audit_code") if audit_code is None else audit_code
            ),
            "is_hiding": (
                audit_data.get("is_hiding") if is_hiding is None else is_hiding
            ),
        }
        await update_audit_reporter_generator_is_editable(update_obj)

        return CreateAuditReportGeneratorResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="更新稽核報告產製項目編輯狀態成功",
            timestamp=datetime.now(timezone.utc),
        )
    except HTTPException as http_exc:
        logger.warning(f"查詢失敗: {http_exc.detail}")
        return CreateAuditReportGeneratorResponse(
            system_msg_code=http_exc.status_code,
            system_msg=str(http_exc.detail),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        logger.exception("更新稽核報告產製項目編輯狀態失敗: " + str(e))
        return CreateAuditReportGeneratorResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="更新稽核報告產製項目編輯狀態失敗",
            timestamp=datetime.now(timezone.utc),
        )


@router.post(
    "/ai/audit-code",
    name="audit report generator: get audit code from AI",
    status_code=status.HTTP_200_OK,
    response_model=GetAuditCodeFromAiResponse,
)
async def update_audit_report_generator_ai_audit_code(
    req: HasuraGetAuditCodeFromAiReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> GetAuditCodeFromAiResponse:
    """從 AI 獲取稽核代碼"""

    try:
        await check_user_perm(["audit-report-generator-all-all"], credentials)

        items = req.input.items
        result_data = []

        for item in items:
            if not item.corrections_content:
                continue

            try:
                ai_resp = await get_audit_code_ai_answer(item.corrections_content)
                if not ai_resp:
                    logger.warning(f"AI 回應為空，item id={item.id}")
                    continue
                if isinstance(ai_resp, dict):
                    audit_code = ai_resp.get("稽核代碼") or ai_resp.get("codes")
                elif isinstance(ai_resp, str):
                    audit_code = ai_resp
                else:
                    logger.warning(f"AI 回傳格式不符，item id={item.id}: {ai_resp}")

                result_data.append(
                    AuditReporterGeneratorItemAuditCode(
                        id=item.id,
                        audit_code=audit_code,
                    )
                )
                audit_data = await check_audit_report_generator_item_status(item.id)
                update_obj = {
                    **audit_data,
                    "audit_code": audit_code or audit_data.get("audit_code"),
                }
                await update_audit_reporter_generator_is_editable(update_obj)
            except Exception as e:
                logger.warning(f"AI 回傳解析錯誤，item id={item.id}: {str(e)}")
                continue

        return GetAuditCodeFromAiResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="成功更新 AI 回傳的稽核代碼",
            timestamp=datetime.now(timezone.utc),
            data=result_data,
        )

    except Exception as e:
        logger.exception("從 AI 獲取稽核代碼失敗: " + str(e))
        return GetAuditCodeFromAiResponse(
            system_msg_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            system_msg="AI 稽核代碼取得失敗",
            timestamp=datetime.now(timezone.utc),
            data=None,
        )


@router.post(
    "/items/sort",
    name="audit report generator: sort audit report generator items by order_num",
    status_code=status.HTTP_201_CREATED,
    response_model=SortAuditReportGeneratorResponse,
)
async def sort_audit_report_generator_items(
    req: HasuraGetAuditReportGeneratorItemsBySessionIdReq,
    _: dict = Depends(verify_hasura_token),
) -> SortAuditReportGeneratorResponse:
    """列出稽核報告產製項目，並依照構面名稱分組 然後照order_num排序並 重新從 1 開始編號"""
    try:
        session_id = req.input.session_id

        audit_report_generator_items = await get_audit_report_generator_items_service(
            audit_session_id=session_id
        )

        # 取得構面資料
        async with get_gql_client() as client:
            dimension_result_resp = await client.execute(
                "app/audit_report_generator/gql/get_dimensions.gql", {}
            )
            dimension_result = DimensionResult(**dimension_result_resp)

        # 分組: 根據 dimension_id 對應出構面名稱
        dimension_map = {str(d.id): d.name for d in dimension_result.phrases}
        grouped_dict: dict[str, list[AuditReportGeneratorItem]] = {}
        for item in audit_report_generator_items:
            dimension_key = str(item["dimension_id"]) if item["dimension_id"] else None

            dimension_name = dimension_map.get(dimension_key, "未分類")
            grouped_dict.setdefault(dimension_name, []).append(item)

        # 包裝為 GroupedAuditReportGeneratorItems 結構
        grouped_data = []

        for dim_name, items in grouped_dict.items():
            sorted_items = sorted(items, key=lambda x: x.get("order_num"))

            # 重新賦予連續的 order_num
            for idx, item in enumerate(sorted_items, start=1):
                item["order_num"] = idx

            grouped_data.append(
                AuditReportGroupByDimension(dimension_name=dim_name, items=sorted_items)
            )
        all_items_to_update = []
        for group in grouped_data:
            for item in group.items:
                item_dict = item.model_dump()
                cleaned = {k: v for k, v in item_dict.items() if v is not None}
                all_items_to_update.append(cleaned)

        # 執行 GraphQL mutation
        async with get_gql_client() as client:
            await client.execute(
                "app/audit_report_generator/gql/update_audit_report_generator_items.gql",
                {"objects": all_items_to_update},
            )
        return CreateAuditReportGeneratorResponse(
            system_msg_code=status.HTTP_200_OK,
            system_msg="排序稽核報告產製項目成功",
            timestamp=datetime.now(timezone.utc),
        )

    except Exception as e:
        logger.exception(f"排序稽核報告產製項目失敗: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="排序稽核報告產製項目失敗",
        )
