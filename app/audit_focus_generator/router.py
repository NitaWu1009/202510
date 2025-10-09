import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.audit_focus_generator.service.extract_checklist_topics import (
    extract_checklist_topics,
)
from app.helper.auth import verify_hasura_token
from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload
from app.utils.document_service import (
    generate_pre_audit_files_by_audit_session_id_audit_session_document_id_file_type_and_dimension_name,
)

from .schema import (
    AuditFocusGeneratorItemsBySessionIdReq,
    AuditFocusGeneratorTopic,
    AuditFocusGeneratorTopicItem,
    CreateAuditFocusGenerator,
    CreateAuditFocusGeneratorItem,
    CreateAuditFocusResponse,
    GenericResponse,
)
from .service.audit_focus_generator_service import get_checklist_ai_answer_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "",
    name="audit focus generator: get audit focus generators by session id",
    status_code=status.HTTP_200_OK,
    response_model=GenericResponse,
)
async def get_audit_focus_generators_by_session_id(
    req: AuditFocusGeneratorItemsBySessionIdReq,
    _: dict = Depends(verify_hasura_token),
) -> GenericResponse:
    """
    根據稽核場次 ID 查詢產製項目，並透過 checklist_item_id 批次查詢 checklist_topic.title。
    """
    session_id = req.input.session_id
    async with get_gql_client() as client:
        gql_result = await client.execute(
            "app/audit_focus_generator/gql/get_audit_focus_generator_by_id.gql",
            {"audit_session_id": session_id},
        )

        generator = gql_result.get("audit_focus_generator")
        if not generator or not generator[0].get("audit_focus_generator_items"):
            return GenericResponse(
                system_msg_code=status.HTTP_404_NOT_FOUND,
                system_msg="未找到稽核重點產製項目",
                data=[],
            )

        items = generator[0]["audit_focus_generator_items"]

        # 收集所有 checklist_item_id（UUID）
        item_ids = list(
            {
                item["checklist_item_id"]
                for item in items
                if item.get("checklist_item_id")
            }
        )

        # 批次查詢所有 title
        title_result = await client.execute(
            "app/audit_focus_generator/gql/get_checklist_title.gql",
            {"topic_ids": item_ids},
        )
        title_rows = title_result.get("checklist_topic", [])

        # 構建 id -> title 對照表
        id_to_title = {row["id"]: row["title"] for row in title_rows}

        # 歸類成 topic
        topic_map: dict[str, list[AuditFocusGeneratorTopicItem]] = {}

        for item in items:
            topic_id = item.get("checklist_item_id")
            title = id_to_title.get(topic_id, "未命名主題")

            topic_item = AuditFocusGeneratorTopicItem(
                checklist_content=item.get("checklist_content"),
                ai_check_item=item.get("ai_check_item"),
                ai_suggestion=item.get("ai_suggestion"),
                order=item.get("order"),
            )

            topic_map.setdefault(title, []).append(topic_item)

        # 整理成回傳格式
        topics = [
            AuditFocusGeneratorTopic(checklist_topic=title, item=items)
            for title, items in topic_map.items()
        ]

        return GenericResponse(
            system_msg_code=status.HTTP_200_OK, system_msg="查詢成功", data=topics
        )


@router.post(
    "/trigger/audit_focus_generator_create",
    name="audit focus generator: create audit focus generator",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateAuditFocusResponse,
)
async def handle_fill_status_event(
    hasura_model_payload: HasuraModelPayload,
    _=Depends(auth_hasura_model),
) -> CreateAuditFocusResponse:
    """
    處理 Hasura 事件，當audit_session_documents.fill_status更新為true時觸發，檢查file_type為checklist_management且pharse為該稽核場次的類型，並建立稽核重點產製流程。
    1. 建立 `audit_focus_generator`。
    2. 根據 `audit_session_document_id` 查詢 get_audit_checklist_document_detail_by_id。
    3. 呼叫 AI Endpoint API 獲取 `ai_check_item` 和 `ai_suggestion`。
    4. 建立 `audit_focus_generator_item`。
    5. 更新 `audit_focus_generator` 在 `audit_session` 中的狀態。
    6. 回傳包含 `audit_focus_generator` 的 ID。
    Args:
        hasura_model_payload (HasuraModelPayload): 包含 Hasura 事件的有效負載。
        _ (Depends): 用於驗證 Hasura 模型的依賴。
    Returns:
        CreateAuditFocusResponse: 包含產製的 `audit_focus_generator` 的 ID。
    Raises:
        HTTPException: 如果處理過程中發生處理稽核重點產製失敗，將返回 500 狀態碼。
    """
    try:
        fill_status = hasura_model_payload.event.data["new"]["fill_status"]
        file_type = hasura_model_payload.event.data["new"]["file_type"]
        audit_session_document_id = hasura_model_payload.event.data["new"]["id"]
        audit_session_id = hasura_model_payload.event.data["new"]["audit_session_id"]
        dimension_name = hasura_model_payload.event.data["new"]["dimension_name"]
        generator_input_id = None

        if fill_status:
            await generate_pre_audit_files_by_audit_session_id_audit_session_document_id_file_type_and_dimension_name(
                audit_session_id=audit_session_id,
                audit_session_document_id=audit_session_document_id,
                file_type=file_type,
                dimension_name=dimension_name,
            )
        # 檢查更新狀態的檔案是否為查檢表
        if fill_status and file_type == "checklist_management":
            async with get_gql_client() as client:

                # 1. 建立 audit_focus_generator
                generator_input = CreateAuditFocusGenerator(
                    audit_session_id=audit_session_id,
                    audit_session_document_id=audit_session_document_id,
                )

                generator_input_resp = await client.execute(
                    "app/audit_focus_generator/gql/insert_audit_focus_generator.gql",
                    {"generator_input": generator_input.model_dump()},
                )
                generator_input_id = generator_input_resp.get(
                    "insert_audit_focus_generator_one"
                ).get("id")
                # 2. 查詢 checklist_entry（根據 audit_session_document_id及audit_session類型）
                result = await client.execute(
                    "app/audit_focus_generator/gql/get_audit_checklist_document_detail_by_id.gql",
                    {"audit_session_document_id": audit_session_document_id},
                )
                topics = await extract_checklist_topics(result)
                sorted_topics = sorted(topics, key=lambda x: x.topic_order)
                ai_response = await get_checklist_ai_answer_service(sorted_topics)
                converted_list = [{"項次": k, **v} for k, v in ai_response.items()]
                checklist_status_map = {
                    0: "符合",
                    1: "部分符合",
                    2: "不符合",
                    3: "不適用",
                }
                for topic in sorted_topics:
                    #     4. 建立 audit_focus_generator_item
                    sorted_checklist_items = sorted(
                        topic.checklist_items, key=lambda x: x.order
                    )
                    for item, converted in zip(sorted_checklist_items, converted_list):
                        result_text = checklist_status_map.get(
                            item.checklist_result, "未知"
                        )
                        reason_text = item.checklist_reason or ""

                        ai_check_item = f"{result_text}\n{reason_text}"
                        generator_item = CreateAuditFocusGeneratorItem(
                            generator_id=generator_input_id,
                            checklist_item_id=item.checklist_item_id,
                            checklist_content=item.checklist_content,
                            ai_check_item=ai_check_item,
                            ai_suggestion=json.dumps(
                                converted, ensure_ascii=False, indent=2
                            ),
                            order=item.order,
                        )

                        await client.execute(
                            "app/audit_focus_generator/gql/insert_audit_focus_generator_item.gql",
                            {"generator_item": generator_item.model_dump()},
                        )
                # 5. 更新 audit_focus_generator 在 audit_session 中的狀態
                await client.execute(
                    "app/audit_focus_generator/gql/update_audit_focus_generator_in_session.gql",
                    {"audit_session_id": audit_session_id},
                )

        return CreateAuditFocusResponse(generator_id=generator_input_id)

    except Exception as e:
        logger.error(f"處理稽核重點產製時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="處理稽核重點產製失敗",
        )
