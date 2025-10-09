"""稽核場次文件備用 Cronjob 服務

處理遺漏的稽核重點產製觸發 - 當原始觸發完全失敗時的備用機制
"""

import json
import logging
from datetime import datetime, timedelta

from app.audit_focus_generator.processing_status import ProcessingStatus
from app.audit_focus_generator.schema import (
    CreateAuditFocusGenerator,
    CreateAuditFocusGeneratorItem,
)
from app.audit_focus_generator.service.audit_focus_generator_service import (
    get_checklist_ai_answer_service,
)
from app.audit_focus_generator.service.extract_checklist_topics import (
    extract_checklist_topics,
)
from app.helper.graphql.client import get_gql_client
from app.utils.document_service import (
    generate_pre_audit_files_by_audit_session_id_audit_session_document_id_file_type_and_dimension_name,
)

logger = logging.getLogger(__name__)


async def process_missed_audit_focus_triggers():
    """
    處理遺漏的稽核重點產製觸發

    查找符合條件但沒有建立 audit_focus_generator 的 audit_session_document 記錄，
    這些可能是由於原始 Hasura 觸發完全失敗導致的遺漏。
    """
    try:
        async with get_gql_client() as client:
            # 查找在過去 24 小時內更新且符合觸發條件但沒有對應 generator 的記錄
            yesterday = datetime.now() - timedelta(days=1)

            missed_documents_result = await client.execute(
                "app/cronjob/gql/get_missed_audit_session_documents.gql",
                {"updated_after": yesterday.isoformat()},
            )

            all_documents = missed_documents_result.get("audit_session_documents", [])

            # 檢查每個文件是否已有 audit_focus_generator
            missed_documents = []
            for doc in all_documents:
                check_result = await client.execute(
                    "app/cronjob/gql/check_audit_focus_generator_exists.gql",
                    {"audit_session_document_id": doc["id"]},
                )
                if not check_result.get("audit_focus_generator"):
                    missed_documents.append(doc)

            if not missed_documents:
                logger.info("沒有遺漏的稽核場次文件需要補救處理")
                return

            logger.info(
                f"找到 {len(missed_documents)} 個遺漏的稽核場次文件需要補救處理"
            )

            # 處理每個遺漏的記錄
            for document in missed_documents:
                try:
                    audit_session_document_id = document["id"]
                    audit_session_id = document["audit_session_id"]
                    file_type = document["file_type"]
                    dimension_name = document.get("dimension_name")

                    logger.info(
                        f"開始補救處理稽核重點產製，document_id: {audit_session_document_id}"
                    )

                    # 1. 建立 audit_focus_generator（帶初始狀態）
                    generator_input = CreateAuditFocusGenerator(
                        audit_session_id=audit_session_id,
                        audit_session_document_id=audit_session_document_id,
                    )

                    generator_input_resp = await client.execute(
                        "app/audit_focus_generator/gql/insert_audit_focus_generator_with_status.gql",
                        {
                            "generator_input": generator_input.model_dump(),
                            "initial_status": ProcessingStatus.PENDING,
                        },
                    )

                    generator_input_id = generator_input_resp.get(
                        "insert_audit_focus_generator_one"
                    ).get("id")

                    logger.info(
                        f"補救建立 audit_focus_generator 成功，generator_id: {generator_input_id}"
                    )

                    # 2. 更新狀態為處理中
                    await client.execute(
                        "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                        {
                            "generator_id": generator_input_id,
                            "status": ProcessingStatus.PROCESSING,
                            "retry_count": 1,
                        },
                    )

                    # 3. 嘗試執行完整流程（如果失敗，讓一般 cronjob 重試）
                    try:
                        # 執行 pre_audit_files 邏輯 - 生成稽核文件檔案
                        logger.info(
                            f"開始生成預稽核文件，document_id: {audit_session_document_id}"
                        )
                        await generate_pre_audit_files_by_audit_session_id_audit_session_document_id_file_type_and_dimension_name(
                            audit_session_id=audit_session_id,
                            audit_session_document_id=audit_session_document_id,
                            file_type=file_type,
                            dimension_name=dimension_name,
                        )
                        logger.info(
                            f"預稽核文件生成完成，document_id: {audit_session_document_id}"
                        )

                        # 查詢 checklist_entry 資料
                        result = await client.execute(
                            "app/audit_focus_generator/gql/get_audit_checklist_document_detail_by_id.gql",
                            {"audit_session_document_id": audit_session_document_id},
                        )

                        # 提取主題資料
                        topics = await extract_checklist_topics(result)
                        if not topics:
                            logger.warning(
                                f"沒有找到稽核清單主題資料，generator_id: {generator_input_id}"
                            )
                            await client.execute(
                                "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                                {
                                    "generator_id": generator_input_id,
                                    "status": ProcessingStatus.FAILED,
                                    "retry_count": 1,
                                },
                            )
                            continue

                        sorted_topics = sorted(topics, key=lambda x: x.topic_order)

                        # 呼叫 AI 服務
                        try:
                            ai_response = await get_checklist_ai_answer_service(
                                sorted_topics
                            )
                            converted_list = [
                                {"項次": k, **v} for k, v in ai_response.items()
                            ]

                            logger.info(
                                f"AI 服務呼叫成功，generator_id: {generator_input_id}"
                            )

                        except Exception as ai_error:
                            logger.error(
                                f"AI 服務呼叫失敗，generator_id: {generator_input_id}, 錯誤: {ai_error}"
                            )
                            # 設為 AI 失敗，讓一般 cronjob 重試
                            await client.execute(
                                "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                                {
                                    "generator_id": generator_input_id,
                                    "status": ProcessingStatus.AI_FAILED,
                                    "retry_count": 1,
                                },
                            )
                            continue

                        # 建立 audit_focus_generator_item 記錄
                        checklist_status_map = {
                            0: "符合",
                            1: "部分符合",
                            2: "不符合",
                            3: "不適用",
                        }

                        generator_items = []
                        for topic in sorted_topics:
                            sorted_checklist_items = sorted(
                                topic.checklist_items, key=lambda x: x.order
                            )

                            for item, converted in zip(
                                sorted_checklist_items, converted_list
                            ):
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
                                generator_items.append(generator_item.model_dump())

                        # 批量插入項目
                        if generator_items:
                            await client.execute(
                                "app/cronjob/gql/batch_insert_generator_items.gql",
                                {"items": generator_items},
                            )

                        # 更新狀態為完成
                        await client.execute(
                            "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                            {
                                "generator_id": generator_input_id,
                                "status": ProcessingStatus.COMPLETED,
                                "retry_count": 1,
                            },
                        )

                        # 更新 audit_session 狀態
                        await client.execute(
                            "app/audit_focus_generator/gql/update_audit_focus_generator_in_session.gql",
                            {"audit_session_id": audit_session_id},
                        )

                        logger.info(
                            f"補救處理稽核重點產製成功，document_id: {audit_session_document_id}, 建立 {len(generator_items)} 個項目"
                        )

                    except Exception as processing_error:
                        logger.error(
                            f"補救處理流程失敗，generator_id: {generator_input_id}, 錯誤: {processing_error}"
                        )
                        # 設為失敗狀態，讓一般 cronjob 重試
                        try:
                            await client.execute(
                                "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                                {
                                    "generator_id": generator_input_id,
                                    "status": ProcessingStatus.FAILED,
                                    "retry_count": 1,
                                },
                            )
                        except:
                            pass  # 忽略狀態更新失敗

                except Exception as document_error:
                    logger.error(
                        f"處理遺漏的稽核場次文件失敗，document_id: {document.get('id')}, 錯誤: {document_error}"
                    )
                    continue  # 繼續處理下一個記錄

            logger.info("遺漏稽核重點產製的補救處理作業完成")

    except Exception as e:
        logger.error(f"遺漏稽核重點產製補救處理作業發生錯誤: {e}")
        raise
