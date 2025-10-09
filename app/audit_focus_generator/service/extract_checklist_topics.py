import logging
from typing import Any, Dict

from fastapi import HTTPException, status

from app.audit_focus_generator.schema import ChecklistEntryInfo, TopicChecklistForAI

logger = logging.getLogger(__name__)


async def extract_checklist_topics(
    graphql_data: Dict[str, Any],
) -> list[TopicChecklistForAI]:
    """
    解析從 GraphQL 查詢回傳的稽核資料，提取稽核主題與其對應的檢查項目。

    此函式將解析 `audit_session_documents` 的層級資料結構，並建構出 AI 所需的主題與檢查項目格式。

    Args:
        graphql_data (Dict[str, Any]): 從 GraphQL 回傳的 JSON 結構資料

    Raises:
        HTTPException:
            - 422 若資料結構異常或欄位缺失
            - 500 若發生未知錯誤

    Returns:
        list[TopicChecklistForAI]: 包含每個稽核主題與對應檢查項目的清單
    """
    try:
        result = []

        audit_docs = graphql_data.get("audit_session_documents", [])
        if not audit_docs:
            return result

        topics = (
            audit_docs[0].get("checklist_documents", {}).get("checklist_topics", [])
        )

        for topic in topics:
            checklist_items = []

            for item in topic.get("checklist_items", []):
                entry = item.get("checklist_entries", [])

                checklist_items.append(
                    ChecklistEntryInfo(
                        checklist_item_id=item.get("id"),
                        checklist_content=item.get("content"),
                        audit_focus=item.get("audit_focus"),
                        audit_basis=item.get("audit_basis"),
                        audit_reference=item.get("audit_reference"),
                        audit_evidence=item.get("audit_evidence"),
                        checklist_result=(
                            entry[0].get("checklist_result") if entry else None
                        ),
                        checklist_reason=(
                            entry[0].get("checklist_reason") if entry else None
                        ),
                        checklist_record=(
                            entry[0].get("checklist_record") if entry else None
                        ),
                        order=item.get("order"),
                    )
                )

            result.append(
                TopicChecklistForAI(
                    topic_title=topic.get("title"),
                    topic_order=topic.get("order"),
                    checklist_items=checklist_items,
                )
            )

        return result

    except (ValueError, KeyError, TypeError) as e:
        logger.error(f"處理 GraphQL 資料時發生資料格式錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="稽核主題資料格式錯誤，請確認 GraphQL 資料結構",
        )
    except Exception as e:
        logger.error(f"處理稽核重點產製時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="處理稽核重點產製失敗",
        )
