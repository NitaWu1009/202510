import base64
import re
import secrets
import string
from datetime import datetime
from enum import StrEnum
from typing import Union

import pytz

EMAIL_REGEX = re.compile(r"^(?!.*\.\.)[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class ConvertType(StrEnum):
    DATE = "date"
    DATE_WITHOUT_DAY = "date_without_day"
    DATETIME = "datetime"


def get_dt_now_with_tz(tz_info: str = "Asia/Taipei") -> datetime:
    """get current datetime with tz"""

    tz = pytz.timezone(tz_info)
    return datetime.now(tz)


def convert_dt_to_tw_str(dt: Union[datetime, str]) -> str:
    """convert datetime to Taiwan date"""
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    tw_year = dt.year - 1911
    # if convert_type == ConvertType.DATETIME:
    return dt.strftime(f"{tw_year}年%m月%d日 %H:%M:%S")


def get_roc_range(min_date: datetime, max_date: datetime) -> str:
    """根據日期範圍輸出民國年月範圍字串"""
    start_year = min_date.year - 1911
    end_year = max_date.year - 1911

    if start_year == end_year:
        # 同一年，輸出起始年月 ~ 結束月
        return f"{start_year:03d}{min_date.month:02d}~{max_date.month:02d}"
    else:
        # 跨年，輸出完整年月 ~ 完整年月
        return (
            f"{start_year:03d}{min_date.month:02d}~{end_year:03d}{max_date.month:02d}"
        )


def convert_date_to_tw_str(date_str: str):
    """convert date to Taiwan date"""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    taiwan_year = dt.year - 1911
    return f"{taiwan_year}年/{dt.month}月"


def get_current_year(is_roc: bool = False, tz_info: str = "Asia/Taipei") -> int:
    """Get the current ROC year (Taiwan calendar year)"""
    tz = pytz.timezone(tz_info)
    now = datetime.now(tz)
    if is_roc:
        return now.year - 1911
    return now.year


def is_valid_email(email: str) -> bool:
    email = email.strip()
    return re.match(EMAIL_REGEX, email) is not None


def is_valid_mobile(phone: str) -> bool:
    """驗證手機"""
    return bool(re.fullmatch(r"^09\d{8}$", phone))


def is_valid_landline(phone: str) -> bool:
    """驗證市話"""
    return bool(re.fullmatch(r"^0\d{1,2}-\d{6,8}$", phone))


def is_valid_phone(phone: str) -> bool:
    """驗證為市話或手機"""
    return is_valid_mobile(phone) or is_valid_landline(phone)


def base64url_decode(data: str) -> bytes:
    # 補齊 padding
    rem = len(data) % 4
    if rem > 0:
        data += "=" * (4 - rem)
    return base64.urlsafe_b64decode(data)


def generate_random_code(length=20):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def parse_date_auto(date_str: str) -> str:
    formats = [
        "%Y/%m/%d",  # 2025/01/03
        "%Y-%m-%d",  # 2025-01-03
        "%Y.%m.%d",  # 2025.01.03
        "%m/%d/%Y",  # 01/03/2025
        "%d/%m/%Y",  # 03/01/2025
        "%d-%m-%Y",  # 03-01-2025
        "%Y/%m/%d %H:%M:%S",  # 2025/01/03 14:22:00
        "%Y-%m-%d %H:%M:%S",  # 2025/01/03 14:22:00
        "%Y-%m-%dT%H:%M:%S",  # ISO timestamp
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            print(f"{date_str}, {dt.date().isoformat()}")
            return dt.date().isoformat()  # 轉為 'YYYY-MM-DD'
        except ValueError:
            continue

    raise ValueError(f"Unsupported date format: {date_str}")
