import asyncio
from typing import Any, Callable

from app.helper.utlis import get_current_year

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


def contains_senior_title(job_title: str) -> bool:
    """判斷 text 是否包含 title_list 中的任何職稱"""
    if not job_title:
        return False
    return any(title in job_title for title in POSITIVE_JOB_TITLE_KEYWORDS)


async def build_next_observer_sort_key(observer: dict[str, Any]):
    """為候選觀察員建立 Key"""
    order_dict = {
        "job_title": 0,
        "security_person": 1,
        "security_category": 2,
        "years_of_security_audit": 3,
        "years_of_security_experience": 4,
    }
    key = []
    get_current_year()
    for field in sorted(order_dict, key=lambda k: order_dict[k]):
        if field == "job_title":
            # "有選擇參加該場次" 最前，其它其次，None 最後
            job_title = observer["job_title"]
            key.append(0 if contains_senior_title(job_title) else 1)
        elif field == "security_person":
            recommender_next_observers = observer["recommender_next_observers"]
            if not recommender_next_observers:
                key.append(0)
                continue
            key.append(0 if recommender_next_observers[0]["is_security_person"] else 1)
        elif field == "security_category":
            recommender_next_observers = observer["recommender_next_observers"]
            if not recommender_next_observers:
                key.append(0)
                continue

            priority = 2
            if "主辦" in recommender_next_observers[0]["security_category"]:
                priority = 0
            elif "協辦" in recommender_next_observers[0]["security_category"]:
                priority = 1
            key.append(priority)
        elif field == "years_of_security_audit":
            recommender_next_observers = observer["recommender_next_observers"]
            if not recommender_next_observers:
                key.append(0)
                continue

            key.append(-recommender_next_observers[0]["years_of_security_audit"])
        elif field == "years_of_security_experience":
            recommender_next_observers = observer["recommender_next_observers"]
            if not recommender_next_observers:
                key.append(0)
                continue

            key.append(-recommender_next_observers[0]["years_of_security_experience"])
        else:
            key.append(0)  # fallback

    return tuple(key)


async def sort_observers_by_conditions(
    data: list[Any], key_fn: Callable[[Any], Any]
) -> list[Any]:
    """排序候選觀察員"""
    keys = await asyncio.gather(*[key_fn(item) for item in data])
    sorted_items = sorted(zip(data, keys), key=lambda x: x[1])
    return [item for item, _ in sorted_items]
