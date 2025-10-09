import asyncio
import re
from typing import Any, Callable

from app.helper.utlis import get_current_year

POSITIVE_COMMENT_KEYWORDS = ["正向", "積極", "技巧佳", "配合度高", "專業"]
NEGATIVE_COMMENT_KEYWORDS = ["不願修改", "配合度差", "拖延", "失聯", "未出席", "負面"]

POSITIVE_JOB_TITLE_KEYWORDS = [
    "主任秘書",
    "司長",
    "副司長",
    "院長",
    "副院長",
    "主任",
    "副主任",
    "組長",
    "副組長",
    "處長",
    "副處長",
    "局長",
    "副局長",
    "高級分析師",
    "科長",
    "編纂",
    "技監",
    "參事",
    "教授",
    "副教授",
    "助理教授",
    "資安長",
    "執行長",
    "所長",
    "副所長",
    "總監",
    "總經理",
    "經理",
    "協理",
    "理事長",
    "副理事長",
    "負責人",
    "創辦人",
    "總裁",
    "顧問",
    "副總",
    "副理",
]
CYBERSECURITY_KEYWORDS = [
    "資安",
    "資訊安全",
    "網路安全",
    "系統安全",
    "滲透測試",
    "資安檢測",
    "資安管理",
    "SOC",
    "SIEM",
    "NIST",
    "ISO 27001",
    "CIS",
    "攻防演練",
    "駭客",
    "資安事件",
    "入侵偵測",
    "防火牆",
    "資安法規",
    "個資保護",
    "資安政策",
    "APT",
    "零信任",
]


def judgment_special_feedback(committee: dict[str, Any]) -> int:
    """根據備註內容評估優先度分數，分數越小優先度越高"""
    if not committee["committee"] or not committee["committee"]["next_committees"]:
        return 50

    priority = 50
    for old_committee in committee["committee"]["next_committees"]:
        comments = old_committee["special_feedback"]
        if not comments:
            return 50
        for kw in POSITIVE_COMMENT_KEYWORDS:
            priority -= len(re.findall(kw, comments))  # 正面關鍵字降低分數（越優先）
        for kw in NEGATIVE_COMMENT_KEYWORDS:
            priority += len(re.findall(kw, comments))  # 負面關鍵字提高分數（越後面）
    return priority


def compute_cybersecurity_priority(text: str) -> int:
    """根據文字中出現的資安關鍵字數量，決定優先度分數（數字越小表示越優先）"""
    if not text:
        return 50  # 預設值，代表普通優先順序
    count = sum(1 for kw in CYBERSECURITY_KEYWORDS if kw in text)
    return 50 - count  # 出現越多資安關鍵字，priority 越小


def contains_senior_title(job_title: str) -> bool:
    """判斷 text 是否包含 title_list 中的任何職稱"""
    if not job_title:
        return False
    return any(title in job_title for title in POSITIVE_JOB_TITLE_KEYWORDS)


async def build_next_committee_sort_key(committee: dict[str, Any]):
    """為候選稽核委員建立 Key"""
    order_dict = {"job_title": 0, "skill": 1}
    key = []
    get_current_year()
    for field in sorted(order_dict, key=lambda k: order_dict[k]):
        if field == "job_title":
            # "有選擇參加該場次" 最前，其它其次，None 最後
            job_title = committee["job_title"]
            key.append(0 if contains_senior_title(job_title) else 1)
        elif field == "skill":
            skill = committee["skill"]
            key.append(compute_cybersecurity_priority(skill))
        else:
            key.append(0)  # fallback

    return tuple(key)


def calculate_attendance_rate(committee: dict[str, Any]) -> float:
    """
    計算單一委員的出席率 = 出席次數 / 總場次數
    若無紀錄則回傳 0.0
    """
    all_committees = committee.get("committee", {}).get("next_committees", [])
    total = 0
    attended = 0

    for next_comm in all_committees:
        audit_sessions = next_comm.get("audit_session_next_committees", [])
        for session in audit_sessions:
            if session.get("is_deleted"):
                continue
            total += 1
            if session.get("is_attend"):
                attended += 1

    if total == 0:
        return 0.0
    return round(attended / total, 2)


async def build_old_committee_sort_key(committee: dict[str, Any]):
    """為資料庫候選稽核委員建立 Key"""
    order_dict = {"special_feedback": 0, "attendance_rate": 1}
    key = []
    for field in sorted(order_dict, key=lambda k: order_dict[k]):
        if field == "special_feedback":
            key.append(judgment_special_feedback(committee))
        elif field == "attend_rate":  # 目前不需要此條件
            attendance_rate = calculate_attendance_rate(committee)
            key.append(1 - attendance_rate)
        else:
            key.append(0)  # fallback

    return tuple(key)


async def sort_committees_by_conditions(
    data: list[Any], key_fn: Callable[[Any], Any]
) -> list[Any]:
    """排序候選稽核委員"""
    keys = await asyncio.gather(*[key_fn(item) for item in data])
    sorted_items = sorted(zip(data, keys), key=lambda x: x[1])
    return [item for item, _ in sorted_items]
