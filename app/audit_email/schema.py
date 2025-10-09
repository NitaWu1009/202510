from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class NdaPrivacyType(StrEnum):
    committee = "committee"
    observer = "observer"


NDA_PRIVACY_CODES = {
    NdaPrivacyType.committee: ["committee_privacy_consent", "committee_nda"],
    NdaPrivacyType.observer: ["observer_privacy_consent", "observer_nda"],
}


class MailType(StrEnum):
    """信件管理類別"""

    # 年度稽核管理
    ## 稽核場次
    committee_session_query = "committee_session_query"  # 稽核委員場次詢問
    observer_session_query = "observer_session_query"  # 觀察員場次詢問
    ## 稽核委員
    send_committee_recommendation = (
        "send_committee_recommendation"  # 發送推薦委員通知信
    )
    committee_intent_notification = (
        "committee_intent_notification"  # 詢問委員意願及結果通知信
    )
    committee_intent_reminder = "committee_intent_reminder"  # 詢問委員意願及結果稽催信
    ## 觀察員
    recommend_observer = "recommend_observer"  # 推薦觀察員
    observer_notification = "observer_notification"  # 觀察員通知信

    # 稽核作業執行
    ## 受稽機關填寫
    auditee_fill_notification = "auditee_fill_notification"  # 受稽機關填寫通知信
    auditee_fill_reminder = "auditee_fill_reminder"  # 受稽機關填寫稽催信
    security_status_presentation_reminder = (
        "security_status_presentation_reminder"  # 資安現況簡報稽催信
    )
    ## 稽核團隊行前通知
    remind_host_pre_audit = "remind_host_pre_audit"  # 提醒主辦人員行前通知信
    committee_pre_audit = "committee_pre_audit"  # 行前通知信(稽核委員)
    observer_pre_audit = "observer_pre_audit"  # 行前通知信(觀察員、觀摩人員)
    committee_review_reminder = "committee_review_reminder"  # 書審稽核委員填寫稽催信
    observer_review_reminder = "observer_review_reminder"  # 書審觀察員填寫稽催信
    visitor_review_reminder = "visitor_review_reminder"  # 書審觀摩人員填寫稽催信
    ## 觀察員稽核文件填報
    observer_feedback_reminder = "observer_feedback_reminder"  # 觀察員心得填寫稽催信
    ## 觀摩人員稽核發現及填報
    visitor_feedback_reminder = "visitor_feedback_reminder"  # 觀摩人員心得填寫稽催信

    # 資料填報功能
    ## 第二方稽核報告
    second_party_report_notification = (
        "second_party_report_notification"  # 第二方稽核報告填報通知信
    )
    second_party_report_reminder = (
        "second_party_report_reminder"  # 第二方稽核報告填報稽催信
    )
    second_party_report_rejection = (
        "second_party_report_rejection"  # 第二方稽核報告填報退回通知信
    )
    second_party_report_result = (
        "second_party_report_result"  # 第二方稽核報告填報審核結果通知信
    )
    ## 網路攻防演練
    network_attack_drill_notification = (
        "network_attack_drill_notification"  # 網路攻防演練填報通知信
    )
    network_attack_drill_reminder = (
        "network_attack_drill_reminder"  # 網路攻防演練填報稽催信
    )
    network_attack_drill_rejection = (
        "network_attack_drill_rejection"  # 網路攻防演練填報退回通知信
    )
    ## 社交工程演練
    social_engineering_drill_notification = (
        "social_engineering_drill_notification"  # 社交工程演練填報通知信
    )
    social_engineering_drill_reminder = (
        "social_engineering_drill_reminder"  # 社交工程演練填報稽催信
    )

    # 稽核管考
    ## 上級 / 中央目的事業主管機關審核
    superior_review_notification = (
        "superior_review_notification"  # 上級/中央目的事業主管機關審查通知信
    )
    # 管考作業
    remind_audit_control = "remind_audit_control"  # 提醒啟動稽核管考通知信
    audit_control_notification = "audit_control_notification"  # 稽核管考通知信
    audit_control_reminder = "audit_control_reminder"  # 稽核管考稽催信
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
    superior_audit_control_reminder = "superior_audit_control_reminder"  # 稽核管考稽催信(上級、中央目的事業主管機關使用)

    # 未分類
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


class MailTemplateDetail(BaseModel):
    """返回信件範本內容"""

    id: UUID
    topic: str
    topic_params: dict | None = None
    content: str
    content_params: dict | None = None
    year: int
    code: str


class MailCallbackUrl(StrEnum):
    """各連結參數對應的 callback url"""

    # 年度稽核管理
    ## 稽核場次
    link_query_member_place = "/callback?login_type=otp&role_name=committee_session_invited&page=YearlyAuditCommitteeSessionWillingnessPage"  # 稽核委員場次詢問
    link_query_observer_place = "/callback?login_type=otp&role_name=observer_session_invited&page=YearlyAuditObserverSessionWillingnessPage"  # 觀察員場次詢問
    ## 稽核委員
    link_recommend_member = "/callback?login_type=otp&role_name=committee_recommender&page=YearlyAuditMemberRecommendedPage"  # 發送推薦委員通知信
    link_query_member = "/callback?login_type=otp&role_name=committee_recommended&page=YearlyAuditMemberWillingnessSurveyPage"  # 詢問委員意願及結果通知信 && 詢問委員意願及結果稽催信
    ## 觀察員
    link_recommend_observer = "/callback?login_type=otp&role_name=observer_recommender&page=YearlyAuditObserverRecommendedPage"  # 推薦觀察員
    link_query_observer = "/callback?login_type=otp&role_name=observer_recommended&page=YearlyAuditObserverWillingnessPage"
    # 稽核作業執行
    ## 受稽機關填寫
    link_place_fill = "/callback?login_type=sso&page=AuditExecutionAuditeeFillPage"  # 受稽機關填寫通知信 && 受稽機關填寫稽催信 && 資安現況簡報稽催信

    ## 稽核團隊行前通知
    link_member_fill_pre = "/callback?login_type=otp&role_name=committee_pre_survey&page=AuditTeamPreDepartureNotificationPage"  # 行前通知信(稽核委員) && 書審稽核委員填寫稽催信
    link_observer_fill_pre = "/callback?login_type=otp&role_name=observer_pre_survey&page=AuditTeamPreDepartureNotificationPage"  # 行前通知信(觀察員) && 書審觀察員填寫稽催信
    link_observation_fill_pre = "/callback?login_type=otp&role_name=guest_pre_survey&page=AuditTeamPreDepartureNotificationPage"  # 行前通知信(觀摩人員) && 書審觀摩人員填寫稽催信

    ## 觀察員稽核文件填報
    link_observer_experience = "/callback?login_type=otp&role_name=observer_onsite_audit&page=ObserverAuditDocumentFillingPage"  # 觀察員心得填寫稽催信
    ## 觀摩人員稽核發現及填報
    link_observation_experience = "/callback?login_type=otp&role_name=guest_onsite_audit&page=AuditExecutionObserverPersonnelReportPage"  # 觀摩人員心得填寫稽催信

    # 資料填報功能
    ## 第二方稽核報告
    link_two = ""  # 第二方稽核報告填報通知信 && 第二方稽核報告填報稽催信 && 第二方稽核報告填報退回通知信 && 第二方稽核報告填報審核結果通知信
    ## 網路攻防演練
    link_net = ""  # 網路攻防演練填報通知信 && 網路攻防演練填報稽催信 && 網路攻防演練填報退回通知信
    ## 社交工程演練
    link_social = ""  # 社交工程演練填報通知信 && 社交工程演練填報稽催信

    # 管考作業
    link_management_assessment = ""  # 提醒啟動稽核管考通知信 && 稽核管考通知信 && 稽核管考稽催信 && 再次管考通知信
    link_management_assessment_sign1 = (
        ""  # 上級/中央目的事業主管機關審查通知信 && 稽核管考審查稽催信
    )
