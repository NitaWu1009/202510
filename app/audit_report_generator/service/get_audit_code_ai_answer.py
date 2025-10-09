import json
import logging

from app.model.ai_service import get_ai_answer_service

logger = logging.getLogger(__name__)


async def get_audit_code_ai_answer(content: str) -> dict:
    """
    使用 AI 服務獲取稽核代碼。

    Args:
        content (str): 稽核內容。

    Returns:
        str: AI 回應的稽核代碼。
    """
    data = {
        "model": "cyber-code-20250610",
        "messages": [
            {
                "role": "user",
                "content": content,
            }
        ],
    }

    resp = await get_ai_answer_service(data)
    return json.loads(resp)
