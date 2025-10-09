import asyncio
import re
from collections import defaultdict
from typing import Any, Callable
from uuid import UUID

from fastapi import HTTPException, status

from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_current_year

MAX_ASSIGNMENT_PER_COMMITTEE = 999
DIMENSION_RULES = {
    "策略面": 2,
    "管理面": ["政府機關", "當然委員"],
    "技術面": ["政府機關", "當然委員"],
    "工業控制": 2,
}

TYPE_REQUIREMENT = {
    "管理面": [["政府機關", "當然委員"], ["學研機構"], ["業界專案"]],
    "技術面": [["政府機關", "當然委員"], ["學研機構"], ["業界專案"]],
}
POSITIVE_KEYWORDS = ["正向", "積極", "技巧佳", "配合度高", "專業"]
NEGATIVE_KEYWORDS = ["不願修改", "配合度差", "拖延", "失聯", "未出席", "負面"]


def judgment_comments(comments: str) -> int:
    """根據備註內容評估優先度分數，分數越小優先度越高"""
    if not comments:
        return 50
    priority = 50
    for kw in POSITIVE_KEYWORDS:
        priority -= len(re.findall(kw, comments))  # 正面關鍵字降低分數（越優先）
    for kw in NEGATIVE_KEYWORDS:
        priority += len(re.findall(kw, comments))  # 負面關鍵字提高分數（越後面）
    return priority


async def get_session_cnt_by_committee_id(committee_id: UUID, year: int) -> int:
    """以稽核委員id取得指定年次參加場次數量"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_session_by_committee_id.gql",
            {"id": committee_id},
        )
        committees = resp["committee"]
    session_count = 0
    for next_committee in committees[0]["next_committees"]:
        if next_committee["is_deleted"]:
            continue
        for session_next_committee in next_committee["audit_session_next_committees"]:
            if session_next_committee["year"] != year:
                continue
            if session_next_committee["is_selected"] is False:
                continue
            session_count += 1
    return session_count


async def build_committee_sort_key(session_committee: dict[str, Any]):
    """為候選稽核委員建立 Key"""
    order_dict = {"attend": 0, "judgment_comments": 1}
    key = []
    current_year = get_current_year()
    for field in sorted(order_dict, key=lambda k: order_dict[k]):
        if field == "attend":
            # "有選擇參加該場次" 最前，其它其次，None 最後
            is_attend = session_committee["is_attend"]
            key.append(0 if is_attend else 1)
        elif field == "attended_last_year":  # 目前不需要此條件
            # "今年有參加過" 排前
            committee_id = session_committee["next_committee"]["committee_id"]
            if not committee_id:
                key.append(1)
                continue
            count = await get_session_cnt_by_committee_id(committee_id, current_year)
            key.append(0 if count > 0 else 1)
        elif field == "judgment_comments":
            key.append(
                judgment_comments(session_committee["next_committee"]["comments"])
            )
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


def pick_next_from_sorted(
    sorted_committees,
    match_fn,
    assigned_count,
    already_ids,
):
    """選取觀察員"""
    for committee in sorted_committees:
        committee_id = committee["next_committees_id"]
        if committee_id in already_ids:
            continue
        if assigned_count[committee_id] >= MAX_ASSIGNMENT_PER_COMMITTEE:
            continue
        if match_fn(committee):
            return committee
    return None


def is_match(comm, dimension_value, type_name):
    """稽核委員是否符合條件"""
    dimension = comm["next_committee"]["dimension"]
    if not dimension:
        return False
    return (
        dimension["name"] == dimension_value
        and comm["next_committee"].get("committee_type", {}).get("name") in type_name
    )


async def sort_committee_by_conditions(
    data: list[Any], key_fn: Callable[[Any], Any]
) -> list[Any]:
    """排序候選稽核委員"""
    keys = await asyncio.gather(*[key_fn(item) for item in data])
    sorted_items = sorted(zip(data, keys), key=lambda x: x[1])
    return [item for item, _ in sorted_items]


async def get_recommendation_committees(next_year: int):
    """取得推薦的稽核委員，推薦規則如下：
    - 回覆「參加」的優先
    - 依委員過往的經驗 與 同仁的備註做挑選
    - 策略2個 , 管理3個(分類 政府機關 OR 當然委員 , 學研機構 , 業界專案 各一個) , 技術3個(分類 政府機關 OR 當然委員 , 學研機構 , 業界專案 各一個) , 工控2個
    - 參加場次盡量平均

    """

    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_session_next_committee.gql",
            {"year": next_year},
        )
        sessions_committees = resp["audit_session_next_committees"]
    if not sessions_committees:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "該年度目前無任何匹配的稽核委員"
        )
    # 對全體先排序（依照 is_attend, 去年場次數）
    sessions_committees = await sort_committees_by_conditions(
        sessions_committees, build_committee_sort_key
    )

    session_map = defaultdict(list)
    for sessions_committee in sessions_committees:
        session_map[sessions_committee["audit_session_id"]].append(sessions_committee)

    # 初始化紀錄
    assigned_count = defaultdict(int)  # 每個 committee_id 的參與次數
    session_members = defaultdict(list)  # 每場次已分配的成員

    # Step 1: 每場配 管理/技術面各 1 實習 + 1 見習（若無則留空）
    for session_id, committees in session_map.items():
        if not committees[0]["audit_session"]["has_ai_recommend_committees"]:
            continue
        sorted_committees = await sort_committees_by_conditions(
            committees, build_committee_sort_key
        )
        already_ids = set()

        # 策略面 2 位
        picked = 0
        for comm in sorted_committees:
            if picked >= 2:
                break
            if (
                not comm["next_committee"]["dimension"]
                or comm["next_committee"]["dimension"].get("name") != "策略面"
            ):
                continue
            comm_id = comm["next_committees_id"]
            if (
                comm_id in already_ids
                or assigned_count[comm_id] >= MAX_ASSIGNMENT_PER_COMMITTEE
            ):
                continue
            session_members[session_id].append(comm)
            assigned_count[comm_id] += 1
            already_ids.add(comm_id)
            picked += 1

        while picked < 2:
            session_members[session_id].append({"placeholder": True, "role": "策略面"})
            picked += 1

        # 管理面 / 技術面
        for dim in ["管理面", "技術面"]:
            for type_options in TYPE_REQUIREMENT[dim]:
                comm = pick_next_from_sorted(
                    sorted_committees,
                    lambda x: is_match(x, dim, type_options),
                    assigned_count,
                    already_ids,
                )
                if comm:
                    comm_id = comm["next_committees_id"]
                    session_members[session_id].append(comm)
                    assigned_count[comm_id] += 1
                    already_ids.add(comm_id)
                else:
                    session_members[session_id].append(
                        {"placeholder": True, "role": f"{dim}_{'/'.join(type_options)}"}
                    )

        # 工控 2 位
        picked = 0
        for comm in sorted_committees:
            if picked >= 2:
                break
            if (
                not comm["next_committee"]["dimension"]
                or comm["next_committee"]["dimension"].get("name") != "工業控制"
            ):
                continue
            comm_id = comm["next_committees_id"]
            if (
                comm_id in already_ids
                or assigned_count[comm_id] >= MAX_ASSIGNMENT_PER_COMMITTEE
            ):
                continue
            session_members[session_id].append(comm)
            assigned_count[comm_id] += 1
            already_ids.add(comm_id)
            picked += 1

        while picked < 2:
            session_members[session_id].append(
                {"placeholder": True, "role": "工業控制"}
            )
            picked += 1
    result = {
        sid: [
            (
                committee["next_committees_id"]
                if isinstance(committee, dict) and "next_committees_id" in committee
                else committee
            )
            for committee in members
        ]
        for sid, members in session_members.items()
    }

    # 觀察每個人被指派的場次次數
    committee_summary = {}
    for _, members in session_members.items():
        for committee in members:
            if committee.get("placeholder"):
                continue
            committee_id = committee["next_committees_id"]
            if committee_id not in committee_summary:
                committee_summary[committee_id] = {
                    "count": assigned_count[committee_id],
                    "committee_type": (
                        committee["next_committee"]
                        .get("committee_type", {})
                        .get("name")
                        if committee["next_committee"].get("committee_type")
                        else None
                    ),
                    "is_attend": committee.get("is_attend"),
                    "dimension": (
                        committee["next_committee"].get("dimension", {}).get("name")
                        if committee["next_committee"].get("dimension")
                        else None
                    ),
                }
    return result, committee_summary
