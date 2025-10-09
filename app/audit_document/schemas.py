from enum import StrEnum


class DocumentType(StrEnum):
    """稽核文件類別"""

    audit_plan = "audit_plan"  # 稽核計畫文件
    audit_summary = "audit_summary"  # 稽核提要文件
    checklist_management = "checklist_management"  # 查檢表管理
    technical_inspection_report = "technical_inspection_report"  # 技術檢測填報項目
    onsite_audit_score_sheet = "onsite_audit_score_sheet"  # 實地稽核評分表
    observer_session_score_weight = (
        "observer_session_score_weight"  # 觀察員場次評分比重設定
    )
    committee_privacy_consent = "committee_privacy_consent"  # 稽核委員個資同意書
    committee_nda = "committee_nda"  # 稽核委員保密切結書
    observer_privacy_consent = "observer_privacy_consent"  # 觀察員個資同意書
    observer_nda = "observer_nda"  # 觀察員保密切結書


class EmailType(StrEnum):
    """稽核相關郵件類別"""

    send_committee_recommendation = (
        "send_committee_recommendation"  # 發送推薦委員通知信
    )
    committee_intent_notification = (
        "committee_intent_notification"  # 詢問委員意願及結果通知信
    )
    committee_intent_reminder = "committee_intent_reminder"  # 詢問委員意願及結果稽催信
    committee_session_query = "committee_session_query"  # 稽核委員場次詢問
    observer_session_query = "observer_session_query"  # 觀察員場次詢問
    committee_session_result_agree = (
        "committee_session_result_agree"  # 稽核委員場次結果(有出席)
    )
    committee_session_result_disagree = (
        "committee_session_result_disagree"  # 稽核委員場次結果(沒有出席)
    )
    observer_session_result_agree = (
        "observer_session_result_agree"  # 觀察員場次結果(有出席)
    )
    observer_session_result_disagree = (
        "observer_session_result_disagree"  # 觀察員場次結果(沒有出席)
    )
    recommend_observer = "recommend_observer"  # 推薦觀察員
    auditee_fill_notification = "auditee_fill_notification"  # 受稽機關填寫通知信
    auditee_fill_reminder = "auditee_fill_reminder"  # 受稽機關填寫稽催信
    security_status_presentation_reminder = (
        "security_status_presentation_reminder"  # 資安現況簡報稽催信
    )
    remind_host_pre_audit = "remind_host_pre_audit"  # 提醒主辦人員行前通知信
    committee_pre_audit = "committee_pre_audit"  # 行前通知信(稽核委員)
    observer_pre_audit = "observer_pre_audit"  # 行前通知信(觀察員、觀摩人員)
    committee_review_reminder = "committee_review_reminder"  # 書審稽核委員填寫稽催信
    observer_review_reminder = "observer_review_reminder"  # 書審觀察員填寫稽催信
    visitor_review_reminder = "visitor_review_reminder"  # 書審觀摩人員填寫稽催信
    observer_feedback_reminder = "observer_feedback_reminder"  # 觀察員心得填寫稽催信
    visitor_feedback_reminder = "visitor_feedback_reminder"  # 觀摩人員心得填寫稽催信
    remind_audit_control = "remind_audit_control"  # 提醒啟動稽核管考通知信
    audit_control_notification = "audit_control_notification"  # 稽核管考通知信
    audit_control_reminder = "audit_control_reminder"  # 稽核管考稽催信
    superior_review_notification = (
        "superior_review_notification"  # 上級/中央目的事業主管機關審查通知信
    )
    audit_control_review_reminder = (
        "audit_control_review_reminder"  # 稽核管考審查稽催信
    )
    audit_control_result_approval = (
        "audit_control_result_approval"  # 管考審核結果通知信(同意)
    )
    audit_control_result_rejection = (
        "audit_control_result_rejection"  # 管考審核結果通知信(不同意)
    )
    audit_control_again = "audit_control_again"  # 再次管考通知信
    second_party_report_notification = (
        "second_party_report_notification"  # 第二方稽核報告填報通知信
    )
    network_attack_drill_notification = (
        "network_attack_drill_notification"  # 網路攻防演練填報通知信
    )
    social_engineering_drill_notification = (
        "social_engineering_drill_notification"  # 社交工程演練填報通知信
    )
    second_party_report_reminder = (
        "second_party_report_reminder"  # 第二方稽核報告填報稽催信
    )
    network_attack_drill_reminder = (
        "network_attack_drill_reminder"  # 網路攻防演練填報稽催信
    )
    social_engineering_drill_reminder = (
        "social_engineering_drill_reminder"  # 社交工程演練填報稽催信
    )
    second_party_report_rejection = (
        "second_party_report_rejection"  # 第二方稽核報告填報退回通知信
    )
    network_attack_drill_rejection = (
        "network_attack_drill_rejection"  # 網路攻防演練填報退回通知信
    )
    second_party_report_result = (
        "second_party_report_result"  # 第二方稽核報告填報審核結果通知信
    )
    superior_audit_control_reminder = "superior_audit_control_reminder"  # 稽核管考稽催信(上級、中央目的事業主管機關使用)


class ImportDocumentType(StrEnum):
    """匯入稽核文件類別"""

    audit_plan = "audit_plan"  # 稽核計畫
    audit_summary = "audit_summary"  # 稽核提要
