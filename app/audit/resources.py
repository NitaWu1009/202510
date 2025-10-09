import re
from pathlib import Path
from uuid import UUID, uuid4

import pandas as pd

from .schemas import AuditsContentUnit, AuditsDoc

ZH_NUMBER_MAP = {
    "一": 1,
    "二": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
}


class AuditsException(Exception):
    pass


def gen_id():
    return str(uuid4())


def safe_str(val):
    return str(val).strip() if pd.notna(val) else ""


def get_audit_content_data(
    fpath: Path, audit_logs_id: UUID, audit_category: str
) -> AuditsDoc:
    """取得 .xlsx 檔案中的文字及架構"""

    df = pd.read_excel(fpath)

    # Step 1: 取得資核準則文本基本資料
    try:
        category, name, init_content, is_active, template = df.loc[
            1, ["類型", "名稱", "起始文字", "狀態", "版型"]
        ]
    except:
        raise AuditsException(
            '需確認標題名稱為"類型"、"名稱"、"起始文字"、"狀態"、"版型欄位"是否有誤'
        )

    if category != audit_category:
        raise AuditsException("準則類型與上傳文本不一致")
    ## is_active 無 / 已廢止##
    is_active = True if is_active == "無" else False
    ## template 縮排 / 不縮排 / QA##
    if template not in ["縮排", "不縮排", "QA"]:
        raise AuditsException('"版型"資料應為縮排、不縮排或QA')
    entries = []
    if category == "資安法FAQ":

        if (
            pd.isna(category)
            or pd.isna(name)
            or pd.isna(is_active)
            or pd.isna(template)
        ):
            raise AuditsException('"類型"、"名稱"、"狀態"、"版型欄位"任一值不得為空')
        init_content = ""
        col_names = {
            "類型",
            "名稱",
            "起始文字",
            "狀態",
            "版型",
            "起始文字",
            "問題",
            "回覆",
            "順序",
        }

        if not col_names.issubset(set(df.columns)):
            raise AuditsException(
                '需確認"類型"、"名稱"、"起始文字"、"狀態"、"版型欄位"、"問題"、"回覆"、"順序"名稱是否有誤'
            )
        # 建立 chapter
        for _, row in df.iterrows():
            if pd.isna(row["問題"]) or pd.isna(row["回覆"]) or pd.isna(row["順序"]):
                continue
            cid = gen_id()
            entries.append(
                {
                    "code": None,
                    "level": "chapter",
                    "name": row["回覆"],
                    "order": (int(row["順序"]) if pd.notna(row["順序"]) else None),
                    "code": row["問題"],
                    "parent_id": None,
                    "id": cid,
                }
            )
    else:

        if (
            pd.isna(category)
            or pd.isna(name)
            or pd.isna(init_content)
            or pd.isna(is_active)
            or pd.isna(template)
        ):
            raise AuditsException(
                '"類型"、"名稱"、"起始文字"、"狀態"、"版型欄位"任一值不得為空'
            )
        col_names = {
            "類型",
            "名稱",
            "起始文字",
            "狀態",
            "版型",
            "章節名稱",
            "章節順序",
            "條代碼",
            "條名稱",
            "條順序",
            "項代碼",
            "項名稱",
            "項順序",
            "款代碼",
            "款名稱",
            "款順序",
        }

        if not col_names.issubset(set(df.columns)):
            raise AuditsException(
                '需確認"類型"、"名稱"、"起始文字"、"狀態"、"版型欄位"、"章節名稱"、"章節順序"、"條代碼"、"條名稱"、"條順序"、"項代碼"、"項名稱"、"項順序"、"款代碼"、"款名稱"、"款順序"名稱是否有誤'
            )
        # Step 2: 修正章節名稱若章節順序有值但章節名稱為空，則補上前一行的章節名稱
        for i in range(1, len(df)):
            if pd.notna(df.loc[i, "章節順序"]) and pd.isna(df.loc[i, "章節名稱"]):
                df.loc[i, "章節名稱"] = df.loc[i - 1, "章節名稱"]

        # Step 3: ffill 欄位 建立 UUID 與節點結構
        filled_df = df.copy()
        filled_df[
            [
                "章節名稱",
                "章節順序",
                "條代碼",
                "條名稱",
                "條順序",
                "項代碼",
                "項名稱",
                "項順序",
            ]
        ] = filled_df[
            [
                "章節名稱",
                "章節順序",
                "條代碼",
                "條名稱",
                "條順序",
                "項代碼",
                "項名稱",
                "項順序",
            ]
        ].ffill()
        chapter_uuid_map = {}
        article_uuid_map = {}
        section_uuid_map = {}

        # 建立 chapter
        for _, row in filled_df.iterrows():
            key = (row["章節名稱"], row["章節順序"])
            if pd.notna(row["章節名稱"]) and key not in chapter_uuid_map:
                cid = gen_id()
                chapter_uuid_map[key] = cid
                entries.append(
                    {
                        "code": None,
                        "level": "chapter",
                        "name": row["章節名稱"],
                        "order": (
                            int(row["章節順序"]) if pd.notna(row["章節順序"]) else None
                        ),
                        "parent_id": None,
                        "id": cid,
                    }
                )

        # 建立 article
        for _, row in filled_df.iterrows():
            code = row["條代碼"]
            chapter_key = (row["章節名稱"], row["章節順序"])
            if pd.notna(code) and code not in article_uuid_map:
                aid = gen_id()
                article_uuid_map[code] = aid
                entries.append(
                    {
                        "code": code,
                        "level": "article",
                        "name": row["條名稱"],
                        "order": (
                            int(row["條順序"]) if pd.notna(row["條順序"]) else None
                        ),
                        "parent_id": chapter_uuid_map.get(chapter_key),
                        "id": aid,
                    }
                )

        # 建立 section
        for _, row in filled_df.iterrows():
            code = row["項代碼"]
            parent_code = row["條代碼"]
            if pd.notna(code) and code not in section_uuid_map:
                sid = gen_id()
                section_uuid_map[code] = sid
                entries.append(
                    {
                        "code": code,
                        "level": "section",
                        "name": row["項名稱"],
                        "order": (
                            int(row["項順序"]) if pd.notna(row["項順序"]) else None
                        ),
                        "parent_id": article_uuid_map.get(parent_code),
                        "id": sid,
                    }
                )

        # 建立 clause
        for _, row in filled_df.iterrows():
            code = row["款代碼"]
            parent_code = row["項代碼"]
            if pd.notna(code):
                entries.append(
                    {
                        "code": code,
                        "level": "clause",
                        "name": row["款名稱"],
                        "order": (
                            int(row["款順序"]) if pd.notna(row["款順序"]) else None
                        ),
                        "parent_id": section_uuid_map.get(parent_code),
                        "id": gen_id(),
                    }
                )
    # 替換 NaN 為 None
    for entry in entries:
        for k, v in entry.items():
            if isinstance(v, float) and pd.isna(v):
                entry[k] = None

    return AuditsDoc(
        category_name=str(category),
        audits_name=str(name),
        init_content=str(init_content),
        is_active=is_active,
        template=str(template),
        content_unit=[
            AuditsContentUnit(**entry, audit_logs_id=audit_logs_id) for entry in entries
        ],
    )


def extract_order(filename):
    """附表中文數字排序用"""

    match = re.search(r"附表([一二三四五六七八九十])", filename)
    if match:
        zh_num = match.group(1)
        return ZH_NUMBER_MAP.get(zh_num, 999)  # 沒找到的放最後
    return 999  # 非附表類的放後面
