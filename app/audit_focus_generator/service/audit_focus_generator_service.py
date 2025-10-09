import json
import logging

from app.audit_focus_generator.schema import TopicChecklistForAI
from app.model.ai_service import get_ai_answer_service

logger = logging.getLogger(__name__)


async def get_checklist_ai_answer_service(
    topics: list[TopicChecklistForAI],
) -> dict:
    """"""
    input_data = []

    for topic in topics:
        topic_title = topic.topic_title
        for item in topic.checklist_items:
            topic_item_content = item.checklist_content
            input_data.append({"項目名稱": topic_title, "內容": topic_item_content})

    # 將 input_data 轉換為 JSON 字串，格式漂亮並保留中文
    input_data_str = json.dumps(input_data, ensure_ascii=False, indent=2)

    data = {
        "model": "cyber-comment-20250617",
        "messages": [
            {
                "role": "user",
                "content": """## 規則 ##
    請正確引用台灣資通安全之相關法規（如《資通安全管理法》及其施行細則、《資通安全責任等級分級辦法》、防護基準等）並且輸出一個 JSON 格式結果。
    規則如下:
    - 法律條文輸出優先順序: 細則/規定/辦法 -> 法/律/條例/通則 -> 附加表格
    - 不改寫文件內容，不要輸出開頭和解釋，只輸出 JSON 格式結果

    ## 範例 ##
    ```
    Input: [{"項目名稱": "各類人員是否依法規要求，接受資通安全教育訓練並完成最低時數？", "內容": "本署之一般使用者與主管，每人每年接受 3 小時以上之資通安全通識教育訓練。"}]
    Output:
    {
        "第一項": {
            "文件內容": "本署之一般使用者與主管，每人每年接受 3 小時以上之資通安全通識教育訓練。"
            "符合法遵": "True"
            "法律條文": "依《資通安全責任等級分級辦法》附表六規定，一般使用者和主管每人每年接受二小時以上之資通安全通識教育訓練"
        }
    }
    ```

    ## 請幫我根據以下內容，了解是否符合法遵需求 ##

    """
                + input_data_str,
            }
        ],
    }
    resp = await get_ai_answer_service(data)
    return json.loads(resp)
