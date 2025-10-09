from enum import StrEnum


class SampleFileCategory(StrEnum):
    committee = "稽核委員資料庫"
    next_committee = "年度稽核委員"
    observer = "觀察員資料庫"
    next_observer = "年度觀察員"
    audit_session = "稽核場次"
    user = "帳號管理"
    annual_defense_rank = "年度攻防演練弱點排名分類"
    audit_content_category_status = "法遵符合情形"
    second_party_audit_report_management = "第二方稽核報告管理"
    cyber_attack_defense_exercise_management = "網路攻防演練管理"
    social_engineering_exercise_management = "社交工程演練管理"
    onsite_audit_score_sheet = "資通安全稽核實地稽核表"
    notify_auditee = "受稽機關現況調查表"
    industry_control_onsite_audit_score_sheet = (
        "工業控制系統或運營科技資安稽核實地稽核紀錄表"
    )
    data_search = "資料檢索"
    audit = "稽核準則"
    audit_faq = "稽核準則FAQ"
    authority = "機關管理"
    checklist = "查檢表管理"
    onsite_audit_score_sheet_template = "實地稽核評分表"


SAMPLE_FILE_PATH_MAPPING = {
    SampleFileCategory.committee: "committee.xlsx",
    SampleFileCategory.next_committee: "next_committee.xlsx",
    SampleFileCategory.observer: "observer.xlsx",
    SampleFileCategory.next_observer: "next_observer.xlsx",
    SampleFileCategory.audit_session: "audit_session.xlsx",
    SampleFileCategory.user: "user.xlsx",
    SampleFileCategory.annual_defense_rank: "annual_defense_rank.xlsx",
    SampleFileCategory.audit_content_category_status: "audit_content_category_status.xlsx",
    SampleFileCategory.second_party_audit_report_management: "second_party_audit_report_management.xlsx",
    SampleFileCategory.cyber_attack_defense_exercise_management: "cyber_attack_defense_exercise_management.xlsx",
    SampleFileCategory.social_engineering_exercise_management: "social_engineering_exercise_management.xlsx",
    SampleFileCategory.onsite_audit_score_sheet: "onsite_audit_score_sheet.xlsx",
    SampleFileCategory.notify_auditee: "notify_auditee.xlsx",
    SampleFileCategory.industry_control_onsite_audit_score_sheet: "industry_control_onsite_audit_score_sheet.xlsx",
    SampleFileCategory.data_search: "data_search.zip",
    SampleFileCategory.audit: "audit.zip",
    SampleFileCategory.audit_faq: "audit-FAQ.zip",
    SampleFileCategory.authority: "authority.xlsx",
    SampleFileCategory.checklist: "checklist.xlsx",
    SampleFileCategory.onsite_audit_score_sheet_template: "onsite_audit_score_sheet_template.xlsx",
}
