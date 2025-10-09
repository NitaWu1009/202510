import asyncio
from collections import defaultdict
from typing import Any, Callable
from uuid import UUID

from fastapi import HTTPException, status

from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_current_year

MAX_SESSION_SIZE = 6
MIN_SESSION_SIZE = 4
EXTRA_SLOT_COUNT = 2
MAX_ASSIGNMENT_PER_OBSERVER = 2


async def get_session_cnt_by_observer_id(observer_id: UUID, year: int) -> int:
    """以觀察員id取得指定年次參加場次數量"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_session_by_observer_id.gql",
            {"id": observer_id},
        )
        observers = resp["observer"]
    session_count = 0
    for next_observer in observers[0]["next_observers"]:
        if next_observer["is_deleted"]:
            continue
        for session_next_observer in next_observer["audit_session_next_observers"]:
            if session_next_observer["year"] != year:
                continue
            if session_next_observer["is_selected"] is False:
                continue
            session_count += 1
    return session_count


async def build_observer_sort_key(session_observer: dict[str, Any]):
    """為候選觀察員建立 Key"""
    order_dict = {"attend": 0, "attended_last_year": 1}
    key = []
    current_year = get_current_year()
    for field in sorted(order_dict, key=lambda k: order_dict[k]):
        if field == "attend":
            # "有選擇參加該場次" 最前，其它其次，None 最後
            is_attend = session_observer["is_attend"]
            key.append(0 if is_attend else 1)
        elif field == "attended_last_year":
            # "今年有參加過" 排前
            observer_id = session_observer["next_observer"]["observer_id"]
            if not observer_id:
                key.append(1)
                continue
            count = await get_session_cnt_by_observer_id(observer_id, current_year)
            key.append(0 if count > 0 else 1)
        else:
            key.append(0)  # fallback

    return tuple(key)


async def sort_observer_by_conditions(
    data: list[Any], key_fn: Callable[[Any], Any]
) -> list[Any]:
    """排序候選觀察員"""
    keys = await asyncio.gather(*[key_fn(item) for item in data])
    sorted_items = sorted(zip(data, keys), key=lambda x: x[1])
    return [item for item, _ in sorted_items]


def pick_next_from_sorted(
    sorted_observers,
    match_fn,
    assigned_count,
    already_ids,
    max_count=MAX_ASSIGNMENT_PER_OBSERVER,
):
    """選取觀察員"""
    for ob in sorted_observers:
        ob_id = ob["next_observers_id"]
        if ob_id in already_ids:
            continue
        if assigned_count[ob_id] >= max_count:
            continue
        if match_fn(ob):
            return ob
    return None


def is_match(ob, dim_name, status_value):
    """觀察員是否符合條件"""
    observer_train_status = ob["next_observer"].get("observer_train_status")
    if not observer_train_status:
        return False
    return (
        ob["next_observer"].get("dimension", {}).get("name") == dim_name
        and observer_train_status.get("value") == status_value
    )


async def get_recommendation_observers(next_year: int):
    """取得推薦的觀察員，推薦規則如下：

    - 回覆「參加」的優先
    - 管理面與技術面要各有一位 實習生與一位見習生 , 最少共四位最多六位
    - 今年參加場次
    - 若已參加2場的不推薦

    """

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_session_next_observer.gql",
            {"year": next_year},
        )
        sessions_observers = resp["audit_session_next_observers"]
    if not sessions_observers:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "該年度目前無任何匹配的觀察員")
    # 對全體先排序（依照 is_attend, 去年場次數）
    sessions_observers = await sort_observer_by_conditions(
        sessions_observers, build_observer_sort_key
    )

    session_map = defaultdict(list)
    for sessions_observer in sessions_observers:
        session_map[sessions_observer["audit_session_id"]].append(sessions_observer)

    # 初始化紀錄
    assigned_count = defaultdict(int)  # 每個 observer_id 的參與次數
    session_members = defaultdict(list)  # 每場次已分配的成員

    # Step 1: 每場配 管理/技術面各 1 實習 + 1 見習（若無則留空）
    for session_id, observers in session_map.items():
        if not observers[0]["audit_session"]["has_ai_recommend_observers"]:
            continue
        sorted_obs = await sort_observer_by_conditions(
            observers, build_observer_sort_key
        )
        already_ids = set()

        for dimension in ["管理面", "技術面"]:
            for train_status in ["實習", "見習"]:
                ob = pick_next_from_sorted(
                    sorted_obs,
                    lambda x: is_match(x, dimension, train_status),
                    assigned_count,
                    already_ids,
                )
                if ob:
                    session_members[session_id].append(ob)
                    assigned_count[ob["next_observers_id"]] += 1
                    already_ids.add(ob["next_observers_id"])
                else:
                    session_members[session_id].append(
                        {"placeholder": True, "role": f"{dimension}_{train_status}"}
                    )

    # Step 2: 補齊每場 4~6 人
    for session_id, observers in session_map.items():
        if not observers[0]["audit_session"]["has_ai_recommend_observers"]:
            continue
        sorted_obs = await sort_observer_by_conditions(
            observers, build_observer_sort_key
        )

        already_ids = {
            m["next_observers_id"]
            for m in session_members[session_id]
            if not m.get("placeholder")
        }
        remaining = [o for o in sorted_obs if o["next_observers_id"] not in already_ids]

        remaining_sorted = sorted(
            remaining, key=lambda x: assigned_count[x["next_observers_id"]]
        )
        # 最多額外新增兩位
        added = 0
        for ob in remaining_sorted:
            ob_id = ob["next_observers_id"]
            if (
                added >= EXTRA_SLOT_COUNT
                or len(
                    [m for m in session_members[session_id] if not m.get("placeholder")]
                )
                >= MAX_SESSION_SIZE
            ):
                break
            if assigned_count[ob_id] >= MAX_ASSIGNMENT_PER_OBSERVER:
                continue
            session_members[session_id].append(ob)
            assigned_count[ob_id] += 1
            added += 1

    result = {
        sid: [
            (
                ob["next_observers_id"]
                if isinstance(ob, dict) and "next_observers_id" in ob
                else ob
            )
            for ob in members
        ]
        for sid, members in session_members.items()
    }

    # 觀察每個人被指派的場次次數
    observer_summary = {}
    for _, members in session_members.items():
        for ob in members:
            if ob.get("placeholder"):
                continue
            ob_id = ob["next_observers_id"]
            if ob_id not in observer_summary:
                observer_summary[ob_id] = {
                    "count": assigned_count[ob_id],
                    "status": (
                        ob["next_observer"]
                        .get("observer_train_status", {})
                        .get("value")
                        if ob["next_observer"].get("observer_train_status")
                        else None
                    ),
                    "is_attend": ob.get("is_attend"),
                    "dimension": (
                        ob["next_observer"].get("dimension", {}).get("name")
                        if ob["next_observer"].get("dimension")
                        else None
                    ),
                }
    return result, observer_summary
