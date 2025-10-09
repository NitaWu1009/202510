from enum import StrEnum

from pydantic import BaseModel

SYSTEM_LOGS_HEADERS = ["操作代碼", "操作名稱", "操作人員", "操作時間", "操作說明"]


class LogCode(StrEnum):
    LOGIN_SUCC = "login_success"
    LOGIN_FAIL = "login_fail"
    OTP_LOGIN_SUCC = "otp_login_success"
    OTP_LOGIN_FAIL = "otp_login_fail"
    DONGLE_LOGIN_SUCC = "dongle_login_success"
    DONGLE_LOGIN_FAIL = "dongle_login_fail"
    SSO_LOGIN_SUCC = "sso_login_success"
    SSO_LOGIN_FAIL = "sso_login_fail"
    # 資料檢索
    DATA_SEARCH_QUERY = "data_search_query"
    DATA_SEARCH_ADD = "data_search_add"
    DATA_SEARCH_IMPORT_MULTI = "data_search_batch_import"
    DATA_SEARCH_EXPORT = "data_search_export"
    DATA_SEARCH_EDIT = "data_search_edit"
    DATA_SEARCH_DOWNLOAD = "data_search_download"
    DATA_SEARCH_BATCH_EXPORT = "data_search_batch_export"
    DATA_SEARCH_DELETE = "data_search_delete"
    # 稽核準則
    AUDIT_QUERY = "audit_query"
    AUDIT_IMPORT = "audit_import"
    AUDIT_EXPORT = "audit_export"
    AUDIT_UPLOAD_ATTACHMENT = "audit_upload_attachment"
    # 稽核場次相關
    AUDIT_SESSION_CREATE = "audit_session_create"
    AUDIT_SESSION_UPDATE = "audit_session_update"
    AUDIT_SESSION_DELETE = "audit_session_delete"
    AUDIT_SESSION_EXPORT = "session_management_export"
    AUDIT_SESSION_IMPORT = "session_management_import"
    AUDIT_SESSION_FILE_DOWNLOAD = "session_management_file_download"
    AUDIT_SESSION_AI_AUDITEE = "session_management_ai_auditee"
    AUDIT_SESSION_AI_AUDIT = "session_management_ai_audit"
    AUDIT_SESSION_AI_OBSERVER = "session_management_ai_observer"
    AUDIT_SESSION_DINGLE_REGISTER = "session_management_dongle_edit"
    AUDIT_SESSION_INQUIRES_COMMITTEE = "session_management_send_audit_sessions"
    AUDIT_SESSION_INQUIRES_OBSERVER = "session_management_send_observer_sessions"
    # 稽核委員
    COMMITTEE_MANAGEMENT_AI_RECOMMENDATION = "committee_management_selection_ai"
    COMMITTEE_PRIVACY_CONSENT_DOWNLOAD = "committee_management_agree_download"
    COMMITTEE_NDA_DOWNLOAD = "committee_management_secret_download"
    COMMITTEE_PRIVACY_CONSENT_UPLOAD = "committee_management_agree_add"
    COMMITTEE_NDA_UPLOAD = "committee_management_secret_add"
    COMMITTEE_RECOMMENDER_INQUIRES = "committee_management_send_audit"
    COMMITTEE_SELECTION = "committee_management_agree_add"
    COMMITTEE_SELECTION_MULTI = "committee_management_batch_willingness"
    COMMITTEE_EXPORT = "committee_management_database_export"
    COMMITTEE_IMPORT = "committee_management_database_import"
    # 觀察員
    OBSERVER_MANAGEMENT_AI_RECOMMENDATION = "observer_management_selection_ai"
    OBSERVER_RECOMMENDER_INQUIRES = "observer_management_recommend"
    OBSERVER_SELECTION_MULTI = "observer_management_selection_send"
    OBSERVER_SELECTION_EXPORT = "observer_management_selection_export"
    OBSERVER_EXPORT = "observer_management_database_export"
    OBSERVER_IMPORT = "observer_management_database_import"
    # 稽核文件
    AUDIT_PLAN_IMPORT = "audit_plan_import"
    AUDIT_PLAN_EXPORT = "audit_plan_export"
    AUDIT_PLAN_ADD = "audit_plan_add"
    AUDIT_PLAN_DOWNLOAD = "audit_plan_download"
    AUDIT_SUMMARY_IMPORT = "audit_summary_import"
    AUDIT_SUMMARY_EXPORT = "audit_summary_export"
    AUDIT_SUMMARY_ADD = "audit_summary_add"
    AUDIT_SUMMARY_DOWNLOAD = "audit_summary_download"
    AUDIT_COMMITTEE_PRIVACY_CONSENT_UPLOAD = "audit_agree_add"
    AUDIT_COMMITTEE_PRIVACY_CONSENT_DOWNLOAD = "audit_agree_download"
    AUDIT_COMMITTEE_NDA_UPLOAD = "audit_secret_add"
    AUDIT_COMMITTEE_NDA_DOWNLOAD = "audit_secret_download"
    AUDIT_OBSERVER_PRIVACY_CONSENT_UPLOAD = "observer_agree_add"
    AUDIT_OBSERVER_PRIVACY_CONSENT_DOWNLOAD = "observer_agree_download"
    AUDIT_OBSERVER_NDA_UPLOAD = "observer_secret_add"
    AUDIT_OBSERVER_NDA_DOWNLOAD = "observer_secret_download"
    AUDIT_CHECKLIST_IMPORT = "checklist_management_import"
    AUDIT_CHECKLIST_EXPORT = "checklist_management_export"
    AUDIT_ONSITE_AUDIT_SCORE_IMPORT = "onsite_audit_score_sheet_import"
    AUDIT_ONSITE_AUDIT_SCORE_EXPORT = "onsite_audit_score_sheet_export"
    # Examination Assignments (管考作業)
    EXAMINATION_ASSIGNMENTS_QUERY = "examination_assignments_query"  # 管考作業-查詢
    EXAMINATION_ASSIGNMENTS_SEND = "examination_assignments_send"  # 管考作業-通知信
    EXAMINATION_ASSIGNMENTS_ADD = "examination_assignments_add"  # 管考作業-新增
    EXAMINATION_ASSIGNMENTS_EDIT = "examination_assignments_edit"  # 管考作業-填寫
    EXAMINATION_ASSIGNMENTS_AGAIN_ADD = (
        "examination_assignments_again_add"  # 管考作業-再次管考
    )

    # Agency Submission (機關填寫)
    AGENCY_SUBMISSION_EDIT = "agency_submission_edit"  # 機關填寫-填寫

    # Central Authority Review (上級/中央目的事業主管機關審核)
    CENTRAL_AUTHORITY_REVIEW_QUERY = (
        "central_authority_review_query"  # 上級/中央目的事業主管機關審核-查詢
    )
    CENTRAL_AUTHORITY_REVIEW_EDIT = (
        "central_authority_review_edit"  # 上級/中央目的事業主管機關審核-審核
    )

    # Competent Authority Review (主管機關審核)
    COMPETENT_AUTHORITY_REVIEW_QUERY = (
        "competent_authority_review_query"  # 主管機關審核-查詢
    )
    COMPETENT_AUTHORITY_REVIEW_EXPORT = (
        "competent_authority_review_export"  # 主管機關審核-匯出
    )
    COMPETENT_AUTHORITY_REVIEW_EDIT = (
        "competent_authority_review_edit"  # 主管機關審核-審核
    )
    # 資料填報功能
    SECOND_PARTY_MANAGEMENT_QUERY = "second_party_manage_query"
    SECOND_PARTY_MANAGEMENT_IMPORT = "second_party_manage_import"
    SECOND_PARTY_MANAGEMENT_EXPORT = "second_party_manage_export"
    SECOND_PARTY_MANAGEMENT_SETTING = "second_party_manage_setting"
    SECOND_PARTY_MANAGEMENT_ADD = "second_party_manage_add"
    SECOND_PARTY_MANAGEMENT_EDIT = "second_party_manage_edit"
    SECOND_PARTY_MANAGEMENT_DELETE = "second_party_manage_del"
    SECOND_PARTY_EDIT = "second_party_edit"
    CYBER_ATTACK_MANAGEMENT_QUERY = "cyber_attack_manage_query"
    CYBER_ATTACK_MANAGEMENT_IMPORT = "cyber_attack_manage_import"
    CYBER_ATTACK_MANAGEMENT_EXPORT = "cyber_attack_manage_export"
    CYBER_ATTACK_MANAGEMENT_SETTING = "cyber_attack_manage_setting"
    CYBER_ATTACK_MANAGEMENT_ADD = "cyber_attack_manage_add"
    CYBER_ATTACK_MANAGEMENT_EDIT = "cyber_attack_manage_edit"
    CYBER_ATTACK_MANAGEMENT_DELETE = "cyber_attack_manage_del"
    CYBER_ATTACK_EDIT = "cyber_attack_edit"
    SOCIAL_ENGINEERING_MANAGEMENT_QUERY = "social_engineering_manage_query"
    SOCIAL_ENGINEERING_MANAGEMENT_IMPORT = "social_engineering_manage_import"
    SOCIAL_ENGINEERING_MANAGEMENT_EXPORT = "social_engineering_manage_export"
    SOCIAL_ENGINEERING_MANAGEMENT_SETTING = "social_engineering_manage_setting"
    SOCIAL_ENGINEERING_MANAGEMENT_ADD = "social_engineering_manage_add"
    SOCIAL_ENGINEERING_MANAGEMENT_EDIT = "social_engineering_manage_edit"
    SOCIAL_ENGINEERING_MANAGEMENT_DELETE = "social_engineering_manage_del"
    SOCIAL_ENGINEERING_QUERY = "social_engineering_query"
    SOCIAL_ENGINEERING_ADD = "social_engineering_add"
    SOCIAL_ENGINEERING_EDIT = "social_engineering_edit"
    ICT_DRILL_COMPLAINT_QUERY = "ict_drill_complaint_query"
    ICT_DRILL_COMPLAINT_ADD = "ict_drill_complaint_add"
    ICT_DRILL_COMPLAINT_EDIT = "ict_drill_complaint_edit"
    ICT_DRILL_AUDIT_EDIT = "ict_drill_audit_edit"
    # 機關管理
    AUTHORITIES_IMPORT = "agency_management_import"
    AUTHORITIES_EXPORT = "agency_management_export"
    # 使用者相關
    USER_EXPORT = "account_management_export"
    USER_IMPORT = "account_management_import"
    USER_REGISTER = "account_management_add"
    # 軌跡記錄
    SYSTEM_LOG_EXPORT = "track_record_export"
    # 行前通知相關
    PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_SUCC = (
        "pre_audit_notification_get_filling_data_success"
    )
    PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_FAIL = (
        "pre_audit_notification_get_filling_data_fail"
    )
    # 智慧儀表板
    DASHBOARD_TABLEAU_UPLOAD = "smart_dashboard_tableau_add"
    DASHBOARD_TABLEAU_DOWNLOAD = "smart_dashboard_tableau_download"
    # 稽核報表產製
    AUDIT_STATISTIC_GENERATOR_TABLEAU_UPLOAD = "audit_report_production_tableau_add"
    AUDIT_STATISTIC_GENERATOR_TABLEAU_DOWNLOAD = (
        "audit_report_production_tableau_download"
    )


class LogInfo(BaseModel):
    code: LogCode
    name: str
    content: str


LOG_DICT = {
    # 登入
    LogCode.LOGIN_SUCC: LogInfo(
        code=LogCode.LOGIN_SUCC, name="A3.0 手動登入", content="Login 人員登入成功"
    ),
    LogCode.LOGIN_FAIL: LogInfo(
        code=LogCode.LOGIN_FAIL, name="A3.0 手動登入", content="Login 人員登入失敗"
    ),
    LogCode.OTP_LOGIN_SUCC: LogInfo(
        code=LogCode.OTP_LOGIN_SUCC, name="A3.0 OTP登入", content="OTP 驗證成功"
    ),
    LogCode.OTP_LOGIN_FAIL: LogInfo(
        code=LogCode.OTP_LOGIN_FAIL, name="A3.0 OTP登入", content="OTP 驗證失敗"
    ),
    LogCode.DONGLE_LOGIN_SUCC: LogInfo(
        code=LogCode.DONGLE_LOGIN_SUCC,
        name="A3.0 Dongle",
        content="Dongle 人員登入成功",
    ),
    LogCode.DONGLE_LOGIN_FAIL: LogInfo(
        code=LogCode.DONGLE_LOGIN_FAIL,
        name="A3.0 Dongle",
        content="Dongle 人員登入失敗",
    ),
    LogCode.SSO_LOGIN_SUCC: LogInfo(
        code=LogCode.SSO_LOGIN_SUCC, name="A3.0 SSO", content="SSO 人員登入成功"
    ),
    LogCode.SSO_LOGIN_FAIL: LogInfo(
        code=LogCode.SSO_LOGIN_FAIL, name="A3.0 SSO", content="SSO 人員登入失敗"
    ),
    # 資料檢索
    LogCode.DATA_SEARCH_QUERY: LogInfo(
        code=LogCode.DATA_SEARCH_QUERY, name="A3.1 資料檢索", content="資料檢索-查詢"
    ),
    LogCode.DATA_SEARCH_BATCH_EXPORT: LogInfo(
        code=LogCode.DATA_SEARCH_BATCH_EXPORT,
        name="A3.1 資料檢索",
        content="資料檢索-批次匯出",
    ),
    LogCode.DATA_SEARCH_ADD: LogInfo(
        code=LogCode.DATA_SEARCH_ADD, name="A3.1 資料檢索", content="資料檢索-新增"
    ),
    LogCode.DATA_SEARCH_IMPORT_MULTI: LogInfo(
        code=LogCode.DATA_SEARCH_IMPORT_MULTI,
        name="A3.1 資料檢索",
        content="資料檢索-批次匯入",
    ),
    LogCode.DATA_SEARCH_DELETE: LogInfo(
        code=LogCode.DATA_SEARCH_DELETE, name="A3.1 資料檢索", content="資料檢索-刪除"
    ),
    LogCode.DATA_SEARCH_EXPORT: LogInfo(
        code=LogCode.DATA_SEARCH_EXPORT, name="A3.1 資料檢索", content="資料檢索-匯出"
    ),
    LogCode.DATA_SEARCH_EDIT: LogInfo(
        code=LogCode.DATA_SEARCH_EDIT, name="A3.1 資料檢索", content="資料檢索-修改"
    ),
    LogCode.DATA_SEARCH_DOWNLOAD: LogInfo(
        code=LogCode.DATA_SEARCH_DOWNLOAD,
        name="A3.1 資料檢索",
        content="資料檢索-檢視/檔案下載",
    ),
    # 稽核準則
    LogCode.AUDIT_QUERY: LogInfo(
        code=LogCode.AUDIT_QUERY, name="A3.2 稽核準則管理", content="稽核準則-查詢"
    ),
    LogCode.AUDIT_IMPORT: LogInfo(
        code=LogCode.AUDIT_IMPORT, name="A3.2 稽核準則管理", content="稽核準則-匯入"
    ),
    LogCode.AUDIT_EXPORT: LogInfo(
        code=LogCode.AUDIT_EXPORT, name="A3.2 稽核準則管理", content="稽核準則-匯出"
    ),
    LogCode.AUDIT_UPLOAD_ATTACHMENT: LogInfo(
        code=LogCode.AUDIT_UPLOAD_ATTACHMENT,
        name="A3.2 稽核準則管理",
        content="稽核準則-上傳附表",
    ),
    # 稽核場次
    LogCode.AUDIT_SESSION_CREATE: LogInfo(
        code=LogCode.AUDIT_SESSION_CREATE, name="稽核場次管理", content="新增"
    ),
    LogCode.AUDIT_SESSION_UPDATE: LogInfo(
        code=LogCode.AUDIT_SESSION_UPDATE, name="稽核場次管理", content="修改"
    ),
    LogCode.AUDIT_SESSION_DELETE: LogInfo(
        code=LogCode.AUDIT_SESSION_DELETE, name="稽核場次管理", content="刪除"
    ),
    LogCode.AUDIT_SESSION_IMPORT: LogInfo(
        code=LogCode.AUDIT_SESSION_IMPORT, name="稽核場次管理", content="匯入"
    ),
    LogCode.AUDIT_SESSION_EXPORT: LogInfo(
        code=LogCode.AUDIT_SESSION_EXPORT, name="稽核場次管理", content="匯出"
    ),
    LogCode.AUDIT_SESSION_AI_AUDITEE: LogInfo(
        code=LogCode.AUDIT_SESSION_AI_AUDITEE,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-AI推薦受稽機關",
    ),
    LogCode.AUDIT_SESSION_AI_AUDIT: LogInfo(
        code=LogCode.AUDIT_SESSION_AI_AUDIT,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-AI推薦稽核委員",
    ),
    LogCode.AUDIT_SESSION_AI_OBSERVER: LogInfo(
        code=LogCode.AUDIT_SESSION_AI_OBSERVER,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-AI推薦觀察員",
    ),
    LogCode.AUDIT_SESSION_DINGLE_REGISTER: LogInfo(
        code=LogCode.AUDIT_SESSION_DINGLE_REGISTER,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-DONGLE寫入",
    ),
    LogCode.AUDIT_SESSION_INQUIRES_COMMITTEE: LogInfo(
        code=LogCode.AUDIT_SESSION_INQUIRES_COMMITTEE,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-發送稽核委員場次詢問",
    ),
    LogCode.AUDIT_SESSION_INQUIRES_OBSERVER: LogInfo(
        code=LogCode.AUDIT_SESSION_INQUIRES_OBSERVER,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-發送觀察員場次詢問",
    ),
    LogCode.AUDIT_SESSION_FILE_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_SESSION_FILE_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核場次管理",
        content="稽核場次管理-稽核歸檔-檔案-瀏覽",
    ),
    # 稽核委員
    LogCode.COMMITTEE_RECOMMENDER_INQUIRES: LogInfo(
        code=LogCode.COMMITTEE_RECOMMENDER_INQUIRES,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-發送推薦委員",
    ),
    LogCode.COMMITTEE_SELECTION: LogInfo(
        code=LogCode.COMMITTEE_SELECTION,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-詢問委員意願和結果-發送意願調查",
    ),
    LogCode.COMMITTEE_SELECTION_MULTI: LogInfo(
        code=LogCode.COMMITTEE_SELECTION_MULTI,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-詢問委員意願和結果-批次發送意願調查",
    ),
    LogCode.COMMITTEE_IMPORT: LogInfo(
        code=LogCode.COMMITTEE_IMPORT,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員資料庫-匯入",
    ),
    LogCode.COMMITTEE_EXPORT: LogInfo(
        code=LogCode.COMMITTEE_EXPORT,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員資料庫-匯出",
    ),
    LogCode.COMMITTEE_MANAGEMENT_AI_RECOMMENDATION: LogInfo(
        code=LogCode.COMMITTEE_MANAGEMENT_AI_RECOMMENDATION,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-遴選年度委員-AI稽核委員推薦",
    ),
    LogCode.COMMITTEE_PRIVACY_CONSENT_DOWNLOAD: LogInfo(
        code=LogCode.COMMITTEE_PRIVACY_CONSENT_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-詢問委員意願和結果-下載個資同意書",
    ),
    LogCode.COMMITTEE_NDA_DOWNLOAD: LogInfo(
        code=LogCode.COMMITTEE_NDA_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-詢問委員意願和結果-下載保密切結書",
    ),
    LogCode.COMMITTEE_PRIVACY_CONSENT_UPLOAD: LogInfo(
        code=LogCode.COMMITTEE_PRIVACY_CONSENT_UPLOAD,
        name="稽A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-詢問委員意願和結果-上傳個資同意書",
    ),
    LogCode.COMMITTEE_NDA_UPLOAD: LogInfo(
        code=LogCode.COMMITTEE_NDA_UPLOAD,
        name="A3.3 年度稽核管理-稽核委員管理",
        content="稽核委員管理-詢問委員意願和結果-上傳保密切結書",
    ),
    # 觀察員
    LogCode.OBSERVER_MANAGEMENT_AI_RECOMMENDATION: LogInfo(
        code=LogCode.OBSERVER_MANAGEMENT_AI_RECOMMENDATION,
        name="A3.3 年度稽核管理-觀察員管理",
        content="觀察員管理-遴選觀察員-AI觀察員推薦",
    ),
    LogCode.OBSERVER_RECOMMENDER_INQUIRES: LogInfo(
        code=LogCode.OBSERVER_RECOMMENDER_INQUIRES,
        name="A3.3 年度稽核管理-觀察員管理",
        content="觀察員管理-發送推薦觀察員",
    ),
    LogCode.OBSERVER_SELECTION_MULTI: LogInfo(
        code=LogCode.OBSERVER_SELECTION_MULTI,
        name="A3.3 年度稽核管理-觀察員管理",
        content="觀察員管理-遴選觀察員-通知信",
    ),
    LogCode.OBSERVER_SELECTION_EXPORT: LogInfo(
        code=LogCode.OBSERVER_SELECTION_EXPORT,
        name="A3.3 年度稽核管理-觀察員管理",
        content="觀察員管理-遴選觀察員-匯出",
    ),
    LogCode.OBSERVER_EXPORT: LogInfo(
        code=LogCode.OBSERVER_EXPORT,
        name="A3.3 年度稽核管理-觀察員管理",
        content="觀察員資料庫-匯出",
    ),
    LogCode.OBSERVER_IMPORT: LogInfo(
        code=LogCode.OBSERVER_IMPORT,
        name="A3.3 年度稽核管理-觀察員管理",
        content="觀察員資料庫-匯入",
    ),
    # 稽核文件
    LogCode.AUDIT_PLAN_ADD: LogInfo(
        code=LogCode.AUDIT_PLAN_ADD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核計畫文件-新增",
    ),
    LogCode.AUDIT_PLAN_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_PLAN_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核計畫文件-瀏覽",
    ),
    LogCode.AUDIT_PLAN_EXPORT: LogInfo(
        code=LogCode.AUDIT_PLAN_EXPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核計畫文件-匯出",
    ),
    LogCode.AUDIT_PLAN_IMPORT: LogInfo(
        code=LogCode.AUDIT_PLAN_IMPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核計畫文件-匯入",
    ),
    LogCode.AUDIT_SUMMARY_ADD: LogInfo(
        code=LogCode.AUDIT_SUMMARY_ADD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核提要文件-新增",
    ),
    LogCode.AUDIT_SUMMARY_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_SUMMARY_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核提要文件-瀏覽",
    ),
    LogCode.AUDIT_SUMMARY_EXPORT: LogInfo(
        code=LogCode.AUDIT_SUMMARY_EXPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核提要文件-匯出",
    ),
    LogCode.AUDIT_SUMMARY_IMPORT: LogInfo(
        code=LogCode.AUDIT_SUMMARY_IMPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核提要文件-匯入",
    ),
    LogCode.AUDIT_COMMITTEE_PRIVACY_CONSENT_UPLOAD: LogInfo(
        code=LogCode.AUDIT_COMMITTEE_PRIVACY_CONSENT_UPLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核委員個資同意書-上傳",
    ),
    LogCode.AUDIT_COMMITTEE_PRIVACY_CONSENT_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_COMMITTEE_PRIVACY_CONSENT_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核委員個資同意書-瀏覽",
    ),
    LogCode.AUDIT_COMMITTEE_NDA_UPLOAD: LogInfo(
        code=LogCode.AUDIT_COMMITTEE_NDA_UPLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核委員保密切結書-上傳",
    ),
    LogCode.AUDIT_COMMITTEE_NDA_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_COMMITTEE_NDA_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="稽核委員保密切結書-瀏覽",
    ),
    LogCode.AUDIT_OBSERVER_PRIVACY_CONSENT_UPLOAD: LogInfo(
        code=LogCode.AUDIT_OBSERVER_PRIVACY_CONSENT_UPLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="觀察員個資同意書-上傳",
    ),
    LogCode.AUDIT_OBSERVER_PRIVACY_CONSENT_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_OBSERVER_PRIVACY_CONSENT_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="觀察員個資同意書-瀏覽",
    ),
    LogCode.AUDIT_OBSERVER_NDA_UPLOAD: LogInfo(
        code=LogCode.AUDIT_OBSERVER_NDA_UPLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="觀察員保密切結書-上傳",
    ),
    LogCode.AUDIT_OBSERVER_NDA_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_OBSERVER_NDA_DOWNLOAD,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="觀察員保密切結書-瀏覽",
    ),
    LogCode.AUDIT_CHECKLIST_IMPORT: LogInfo(
        code=LogCode.AUDIT_CHECKLIST_IMPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="查檢表管理-匯入",
    ),
    LogCode.AUDIT_CHECKLIST_EXPORT: LogInfo(
        code=LogCode.AUDIT_CHECKLIST_EXPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="查檢表管理-匯出",
    ),
    LogCode.AUDIT_ONSITE_AUDIT_SCORE_IMPORT: LogInfo(
        code=LogCode.AUDIT_ONSITE_AUDIT_SCORE_IMPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="實地稽核評分表-匯入",
    ),
    LogCode.AUDIT_ONSITE_AUDIT_SCORE_EXPORT: LogInfo(
        code=LogCode.AUDIT_ONSITE_AUDIT_SCORE_EXPORT,
        name="A3.3 年度稽核管理-稽核文件管理",
        content="實地稽核評分表-匯出",
    ),
    # 機關管理
    LogCode.AUTHORITIES_IMPORT: LogInfo(
        code=LogCode.AUTHORITIES_IMPORT,
        name="A3.10 機關管理",
        content="機關管理-匯入",
    ),
    LogCode.AUTHORITIES_EXPORT: LogInfo(
        code=LogCode.AUTHORITIES_EXPORT,
        name="A3.10 機關管理",
        content="機關管理-匯出",
    ),
    # 使用者
    LogCode.USER_EXPORT: LogInfo(
        code=LogCode.USER_EXPORT,
        name="A3.9 權限管理-帳號管理",
        content="帳號管理-匯出",
    ),
    LogCode.USER_IMPORT: LogInfo(
        code=LogCode.USER_IMPORT,
        name="A3.9 權限管理-帳號管理",
        content="帳號管理-匯入",
    ),
    LogCode.USER_REGISTER: LogInfo(
        code=LogCode.USER_REGISTER,
        name="A3.9 權限管理-帳號管理",
        content="帳號管理-新增",
    ),
    # 軌跡記錄
    LogCode.SYSTEM_LOG_EXPORT: LogInfo(
        code=LogCode.SYSTEM_LOG_EXPORT,
        name="A3.11 軌跡記錄",
        content="軌跡記錄-匯出",
    ),
    LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_SUCC: LogInfo(
        code=LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_SUCC,
        name="取得行前通知書面填寫資料",
        content="成功",
    ),
    LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_FAIL: LogInfo(
        code=LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_FAIL,
        name="取得行前通知書面填寫資料",
        content="失敗",
    ),
    # 智慧儀表板
    LogCode.DASHBOARD_TABLEAU_UPLOAD: LogInfo(
        code=LogCode.DASHBOARD_TABLEAU_UPLOAD,
        name="A3.8 智慧儀表板",
        content="智慧儀表板-Tableau 上傳",
    ),
    LogCode.DASHBOARD_TABLEAU_DOWNLOAD: LogInfo(
        code=LogCode.DASHBOARD_TABLEAU_DOWNLOAD,
        name="A3.8 智慧儀表板",
        content="智慧儀表板-Tableau 下載",
    ),
    # 稽核報表產製
    LogCode.AUDIT_STATISTIC_GENERATOR_TABLEAU_UPLOAD: LogInfo(
        code=LogCode.AUDIT_STATISTIC_GENERATOR_TABLEAU_UPLOAD,
        name="A3.7 稽核報表產製",
        content="稽核報表產製-Tableau 上傳",
    ),
    LogCode.AUDIT_STATISTIC_GENERATOR_TABLEAU_DOWNLOAD: LogInfo(
        code=LogCode.AUDIT_STATISTIC_GENERATOR_TABLEAU_DOWNLOAD,
        name="A3.7 稽核報表產製",
        content="稽核報表產製-Tableau 下載",
    ),
    # 管考作業
    LogCode.EXAMINATION_ASSIGNMENTS_QUERY: LogInfo(
        code=LogCode.EXAMINATION_ASSIGNMENTS_QUERY,
        name="A3.5 稽核管考",
        content="管考作業-查詢",
    ),
    LogCode.EXAMINATION_ASSIGNMENTS_SEND: LogInfo(
        code=LogCode.EXAMINATION_ASSIGNMENTS_SEND,
        name="A3.5 稽核管考",
        content="管考作業-通知信",
    ),
    LogCode.EXAMINATION_ASSIGNMENTS_ADD: LogInfo(
        code=LogCode.EXAMINATION_ASSIGNMENTS_ADD,
        name="A3.5 稽核管考",
        content="管考作業-新增",
    ),
    LogCode.EXAMINATION_ASSIGNMENTS_EDIT: LogInfo(
        code=LogCode.EXAMINATION_ASSIGNMENTS_EDIT,
        name="A3.5 稽核管考",
        content="管考作業-填寫",
    ),
    LogCode.EXAMINATION_ASSIGNMENTS_AGAIN_ADD: LogInfo(
        code=LogCode.EXAMINATION_ASSIGNMENTS_AGAIN_ADD,
        name="A3.5 稽核管考",
        content="管考作業-再次管考",
    ),
    LogCode.AGENCY_SUBMISSION_EDIT: LogInfo(
        code=LogCode.AGENCY_SUBMISSION_EDIT,
        name="A3.5 稽核管考",
        content="機關填寫-填寫",
    ),
    LogCode.CENTRAL_AUTHORITY_REVIEW_QUERY: LogInfo(
        code=LogCode.CENTRAL_AUTHORITY_REVIEW_QUERY,
        name="A3.5 稽核管考",
        content="上級/中央目的事業主管機關審核-查詢",
    ),
    LogCode.CENTRAL_AUTHORITY_REVIEW_EDIT: LogInfo(
        code=LogCode.CENTRAL_AUTHORITY_REVIEW_EDIT,
        name="A3.5 稽核管考",
        content="上級/中央目的事業主管機關審核-審核",
    ),
    LogCode.COMPETENT_AUTHORITY_REVIEW_QUERY: LogInfo(
        code=LogCode.COMPETENT_AUTHORITY_REVIEW_QUERY,
        name="A3.5 稽核管考",
        content="主管機關審核-查詢",
    ),
    LogCode.COMPETENT_AUTHORITY_REVIEW_EXPORT: LogInfo(
        code=LogCode.COMPETENT_AUTHORITY_REVIEW_EXPORT,
        name="A3.5 稽核管考",
        content="主管機關審核-匯出",
    ),
    LogCode.COMPETENT_AUTHORITY_REVIEW_EDIT: LogInfo(
        code=LogCode.COMPETENT_AUTHORITY_REVIEW_EDIT,
        name="A3.5 稽核管考",
        content="主管機關審核-審核",
    ),
    # 資料填報功能
    LogCode.SECOND_PARTY_MANAGEMENT_QUERY: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_QUERY,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-查詢",
    ),
    LogCode.SECOND_PARTY_MANAGEMENT_IMPORT: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_IMPORT,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-匯入",
    ),
    LogCode.SECOND_PARTY_MANAGEMENT_EXPORT: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_EXPORT,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-匯出",
    ),
    LogCode.SECOND_PARTY_MANAGEMENT_SETTING: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_SETTING,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-填寫日期設定",
    ),
    LogCode.SECOND_PARTY_MANAGEMENT_ADD: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_ADD,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-新增",
    ),
    LogCode.SECOND_PARTY_MANAGEMENT_EDIT: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_EDIT,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-編輯",
    ),
    LogCode.SECOND_PARTY_MANAGEMENT_DELETE: LogInfo(
        code=LogCode.SECOND_PARTY_MANAGEMENT_DELETE,
        name="A3.6 資料填報功能",
        content="第二方稽核報告管理-刪除",
    ),
    LogCode.SECOND_PARTY_EDIT: LogInfo(
        code=LogCode.SECOND_PARTY_EDIT,
        name="A3.6 資料填報功能",
        content="第二方稽核報告-編輯",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_QUERY: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_QUERY,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-查詢",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_IMPORT: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_IMPORT,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-匯入",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_EXPORT: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_EXPORT,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-匯出",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_SETTING: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_SETTING,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-填寫結束日期設定",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_ADD: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_ADD,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-新增",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_EDIT: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_EDIT,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-編輯",
    ),
    LogCode.CYBER_ATTACK_MANAGEMENT_DELETE: LogInfo(
        code=LogCode.CYBER_ATTACK_MANAGEMENT_DELETE,
        name="A3.6 資料填報功能",
        content="網路攻防演練管理-刪除",
    ),
    LogCode.CYBER_ATTACK_EDIT: LogInfo(
        code=LogCode.CYBER_ATTACK_EDIT,
        name="A3.6 資料填報功能",
        content="網路攻防演練-編輯",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_QUERY: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_QUERY,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-查詢",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_IMPORT: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_IMPORT,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-匯入",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_EXPORT: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_EXPORT,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-匯出",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_SETTING: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_SETTING,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-填寫日期與次數設定",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_ADD: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_ADD,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-新增",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_EDIT: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_EDIT,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-編輯",
    ),
    LogCode.SOCIAL_ENGINEERING_MANAGEMENT_DELETE: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_MANAGEMENT_DELETE,
        name="A3.6 資料填報功能",
        content="社交工程演練管理-刪除",
    ),
    LogCode.SOCIAL_ENGINEERING_QUERY: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_QUERY,
        name="A3.6 資料填報功能",
        content="社交工程演練-查詢",
    ),
    LogCode.SOCIAL_ENGINEERING_ADD: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_ADD,
        name="A3.6 資料填報功能",
        content="社交工程演練-新增",
    ),
    LogCode.SOCIAL_ENGINEERING_EDIT: LogInfo(
        code=LogCode.SOCIAL_ENGINEERING_EDIT,
        name="A3.6 資料填報功能",
        content="社交工程演練-編輯",
    ),
    LogCode.ICT_DRILL_COMPLAINT_QUERY: LogInfo(
        code=LogCode.ICT_DRILL_COMPLAINT_QUERY,
        name="A3.6 資料填報功能",
        content="資通系統實價演練申訴書-查詢",
    ),
    LogCode.ICT_DRILL_COMPLAINT_ADD: LogInfo(
        code=LogCode.ICT_DRILL_COMPLAINT_ADD,
        name="A3.6 資料填報功能",
        content="資通系統實價演練申訴書-新增",
    ),
    LogCode.ICT_DRILL_COMPLAINT_EDIT: LogInfo(
        code=LogCode.ICT_DRILL_COMPLAINT_EDIT,
        name="A3.6 資料填報功能",
        content="資通系統實價演練申訴書-編輯",
    ),
    LogCode.ICT_DRILL_AUDIT_EDIT: LogInfo(
        code=LogCode.ICT_DRILL_AUDIT_EDIT,
        name="A3.6 資料填報功能",
        content="資通系統實價演練審核-審核",
    ),
}
