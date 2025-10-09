import logging

logger = logging.getLogger(__name__)


def format_graphql_value(value) -> str:
    """把 Python dict/list/基本類型遞迴轉成 GraphQL 參數字串（非 JSON 格式）"""
    if isinstance(value, dict):
        items = [f"{k}: {format_graphql_value(v)}" for k, v in value.items()]
        return "{" + ", ".join(items) + "}"
    elif isinstance(value, list):
        items = [format_graphql_value(v) for v in value]
        return "[" + ", ".join(items) + "]"
    elif isinstance(value, str):
        # 這邊不加雙引號，假設都是 graphql enum 或 field 名稱
        return value
    elif isinstance(value, bool):
        return "true" if value else "false"
    elif value is None:
        return "null"
    else:
        return str(value)


def generate_field_str(fields: list) -> str:
    """
    將巢狀欄位清單轉換為 GraphQL 查詢的欄位字串結構

    支援字串欄位、巢狀子查詢，並處理 where 與 order_by 條件
    傳入格式示例如：
        [
            "id",
            "name",
            {
                "sub_items": {
                    "where": {"is_deleted": {"_eq": False}},
                    "order_by": {"order": "asc"},
                    "fields": ["id", "title"]
                }
            }
        ]

    回傳對應的 GraphQL 字串：
        id
        name
        sub_items(where: {is_deleted: {_eq: false}}, order_by: {order: asc}) {
            id
            title
        }
    """
    lines = []
    for field in fields:
        if isinstance(field, str):
            lines.append(field)
        elif isinstance(field, dict):
            for key, value in field.items():
                args = []
                if isinstance(value, dict):
                    if "where" in value:
                        where_str = format_graphql_value(value["where"])
                        args.append(f"where: {where_str}")
                    if "order_by" in value:
                        order_by_str = format_graphql_value(value["order_by"])
                        args.append(f"order_by: {order_by_str}")
                    nested_fields = generate_field_str(value.get("fields", []))
                else:
                    nested_fields = ""
                args_str = f"({', '.join(args)})" if args else ""
                lines.append(f"{key}{args_str} {{\n        {nested_fields}\n    }}")
    return "\n        ".join(lines)


def generate_get_query(table: str, fields: list) -> str:
    field_str = generate_field_str(fields)
    return f"""
    query getItemByFields($where: {table}_bool_exp = {{}}) {{
        {table}(where: $where) {{
            {field_str}
        }}
    }}
    """
