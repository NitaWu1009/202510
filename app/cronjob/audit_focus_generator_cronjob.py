import json
import logging
from datetime import datetime, timedelta

from app.audit_focus_generator.processing_status import ProcessingStatus
from app.audit_focus_generator.schema import CreateAuditFocusGeneratorItem
from app.audit_focus_generator.service.audit_focus_generator_service import (
    get_checklist_ai_answer_service,
)
from app.audit_focus_generator.service.extract_checklist_topics import (
    extract_checklist_topics,
)
from app.helper.graphql.client import get_gql_client

logger = logging.getLogger(__name__)


async def retry_failed_audit_focus_generation():
    """
    稽核重點產製重試邏輯

    只查詢狀態為 'pending'、'ai_failed' 或 'failed' 的記錄，並限制重試次數
    """
    MAX_RETRY_COUNT = 5  # 最多重試5次

    try:
        async with get_gql_client() as client:
            # 1. 只查詢需要重試且未超過重試次數限制的記錄
            pending_generators_result = await client.execute(
                "app/cronjob/gql/get_generators_by_status.gql",
                {
                    "status_list": ProcessingStatus.get_retry_status(),
                    "max_retry_count": MAX_RETRY_COUNT,
                },
            )

            pending_generators = pending_generators_result.get(
                "audit_focus_generator", []
            )

            if not pending_generators:
                logger.info("沒有需要重試的稽核重點產製記錄")
                return

            logger.info(f"找到 {len(pending_generators)} 個需要重試的稽核重點產製記錄")

            # 2. 處理每個待重試的記錄
            for generator in pending_generators:
                try:
                    generator_id = generator["id"]
                    audit_session_document_id = generator["audit_session_document_id"]
                    current_status = generator.get(
                        "processing_status", ProcessingStatus.PENDING
                    )
                    current_retry_count = generator.get("retry_count", 0) or 0

                    # 檢查是否超過重試次數
                    if current_retry_count >= MAX_RETRY_COUNT:
                        logger.warning(
                            f"generator_id: {generator_id} 已達最大重試次數 {MAX_RETRY_COUNT}，設為永久失敗"
                        )
                        await client.execute(
                            "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                            {
                                "generator_id": generator_id,
                                "status": ProcessingStatus.PERMANENTLY_FAILED,
                                "retry_count": current_retry_count,
                            },
                        )
                        continue

                    # 3. 增加重試次數並更新狀態為處理中
                    new_retry_count = current_retry_count + 1
                    await client.execute(
                        "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                        {
                            "generator_id": generator_id,
                            "status": ProcessingStatus.PROCESSING,
                            "retry_count": new_retry_count,
                        },
                    )

                    logger.info(
                        f"開始重試稽核重點產製，generator_id: {generator_id}, 前狀態: {current_status}, 重試次數: {new_retry_count}"
                    )

                    # 4. 查詢 checklist_entry 資料（加上快取機制）
                    result = await client.execute(
                        "app/audit_focus_generator/gql/get_audit_checklist_document_detail_by_id.gql",
                        {"audit_session_document_id": audit_session_document_id},
                    )

                    # 5. 提取主題資料
                    topics = await extract_checklist_topics(result)
                    if not topics:
                        logger.warning(
                            f"沒有找到稽核清單主題資料，generator_id: {generator_id}"
                        )
                        await client.execute(
                            "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                            {
                                "generator_id": generator_id,
                                "status": ProcessingStatus.FAILED,
                                "retry_count": new_retry_count,
                            },
                        )
                        continue

                    sorted_topics = sorted(topics, key=lambda x: x.topic_order)

                    # 6. 呼叫 AI 服務（加上重試機制）
                    ai_response = None
                    max_retries = 3

                    for retry_count in range(max_retries):
                        try:
                            ai_response = await get_checklist_ai_answer_service(
                                sorted_topics
                            )
                            logger.info(
                                f"AI 服務呼叫成功，generator_id: {generator_id}, 重試次數: {retry_count}"
                            )
                            break

                        except Exception as ai_error:
                            logger.warning(
                                f"AI 服務呼叫失敗 (第 {retry_count + 1} 次)，generator_id: {generator_id}, 錯誤: {ai_error}"
                            )
                            if retry_count == max_retries - 1:
                                # 最後一次重試失敗，更新狀態並跳過
                                await client.execute(
                                    "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                                    {
                                        "generator_id": generator_id,
                                        "status": ProcessingStatus.AI_FAILED,
                                        "retry_count": new_retry_count,
                                    },
                                )
                                raise ai_error

                    if not ai_response:
                        continue

                    converted_list = [{"項次": k, **v} for k, v in ai_response.items()]

                    # 7. 清理舊的不完整項目
                    await client.execute(
                        "app/cronjob/gql/delete_incomplete_generator_items.gql",
                        {"generator_id": generator_id},
                    )

                    # 8. 批量建立 audit_focus_generator_item 記錄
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
                                generator_id=generator_id,
                                checklist_item_id=item.checklist_item_id,
                                checklist_content=item.checklist_content,
                                ai_check_item=ai_check_item,
                                ai_suggestion=json.dumps(
                                    converted, ensure_ascii=False, indent=2
                                ),
                                order=item.order,
                            )
                            generator_items.append(generator_item.model_dump())

                    # 批量插入（提升性能）
                    if generator_items:
                        await client.execute(
                            "app/cronjob/gql/batch_insert_generator_items.gql",
                            {"items": generator_items},
                        )

                    # 9. 更新 audit_focus_generator 狀態為完成
                    await client.execute(
                        "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                        {
                            "generator_id": generator_id,
                            "status": ProcessingStatus.COMPLETED,
                            "retry_count": new_retry_count,
                        },
                    )

                    # 10. 更新 audit_session 中的狀態
                    await client.execute(
                        "app/audit_focus_generator/gql/update_audit_focus_generator_in_session.gql",
                        {"audit_session_id": generator["audit_session_id"]},
                    )

                    logger.info(
                        f"稽核重點產製重試成功，generator_id: {generator_id}, 建立 {len(generator_items)} 個項目"
                    )

                except Exception as item_error:
                    logger.error(
                        f"處理稽核重點產製記錄失敗，generator_id: {generator.get('id')}, 錯誤: {item_error}"
                    )

                    # 發生錯誤時更新狀態
                    try:
                        current_retry_count = generator.get("retry_count", 0) or 0
                        await client.execute(
                            "app/cronjob/gql/update_generator_status_with_retry_count.gql",
                            {
                                "generator_id": generator.get("id"),
                                "status": ProcessingStatus.FAILED,
                                "retry_count": current_retry_count + 1,
                            },
                        )
                    except:
                        pass  # 忽略狀態更新失敗

                    continue

            logger.info("稽核重點產製重試作業完成")

    except Exception as e:
        logger.error(f"稽核重點產製重試作業發生錯誤: {e}")
        raise


async def cleanup_old_failed_records():
    """
    清理過期的失敗記錄

    定期清理超過一定時間且狀態為 'failed' 或 'permanently_failed' 的記錄，避免資料累積
    """
    try:
        async with get_gql_client() as client:
            # 清理7天前的失敗記錄
            cleanup_before = datetime.now() - timedelta(days=7)

            result = await client.execute(
                "app/cronjob/gql/cleanup_old_failed_generators.gql",
                {
                    "cleanup_before": cleanup_before.isoformat(),
                    "status_list": [
                        ProcessingStatus.FAILED,
                        ProcessingStatus.PERMANENTLY_FAILED,
                    ],
                },
            )

            deleted_count = result.get("delete_audit_focus_generator", {}).get(
                "affected_rows", 0
            )
            logger.info(f"清理了 {deleted_count} 個過期的失敗記錄")

    except Exception as e:
        logger.error(f"清理過期失敗記錄時發生錯誤: {e}")
