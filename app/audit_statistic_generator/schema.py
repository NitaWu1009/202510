from enum import StrEnum

ALLOW_TABLEAU_EXT = ".png"

MAX_FILE_SIZE = 20 * 1024 * 1024


class TableauFileType(StrEnum):
    dashboard = "dashboard"
    audit_statistic_generator = "audit_statistic_generator"
