import json
import logging
from typing import Any, Dict

import requests

from app.core.config import ACS_CHAT_API_ENDPOINT, ACS_CHAT_API_HEADERS

logger = logging.getLogger(__name__)


async def get_ai_answer_service(data: Dict[str, Any]) -> str:
    try:
        response = requests.post(
            ACS_CHAT_API_ENDPOINT,
            headers=ACS_CHAT_API_HEADERS,
            data=json.dumps(data),
        )
        response.raise_for_status()  # 如果不是 2xx，會丟出 HTTPError

        result = response.json()
        content_output = result["choices"][0]["message"]["content"]

        return content_output

    except requests.exceptions.HTTPError as http_err:
        logger.error(
            f"HTTP 錯誤: {http_err.response.status_code} - {http_err.response.text}"
        )
    except requests.exceptions.RequestException as req_err:
        logger.error(f"請求異常: {req_err}")
    except KeyError as key_err:
        logger.error(f"回應格式錯誤，缺少欄位: {key_err}")
    except Exception as e:
        logger.error(f"未預期錯誤: {e}")

    # 回傳預設錯誤訊息
    return "無法取得 AI 回應，請稍後再試"
