from typing import Any


def build_session_recommend_sort_key(audit_session: dict[str, Any], order_dict: dict):
    """建立受稽機關排序的 Key"""
    key = []

    for field in sorted(order_dict, key=lambda k: order_dict[k]):
        if field == "security_level_order":
            # "A" 最前，其它其次，None 最後
            level = audit_session.security_level
            key.append(0 if level == "A" else (1 if level else 2))
        elif field == "executive_yuan_order":
            # "中央機關" 排前
            prop = audit_session.property_name
            key.append(0 if prop == "中央機關" else 1)
        elif field == "audit_interval_days_order":
            # 年份越小越前，None 視為最大
            year = audit_session.year
            key.append(year if year is not None else float("inf"))
        else:
            key.append(0)  # fallback

    return tuple(key)
