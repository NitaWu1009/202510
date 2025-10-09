import calendar
from datetime import date


def get_date_range_by_year_month(year: int, month: int = None):
    """return first day, last day"""
    if month:
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)
    month = 12
    last_day = calendar.monthrange(year, month)[1]
    return date(year, 1, 1), date(year, month, last_day)
