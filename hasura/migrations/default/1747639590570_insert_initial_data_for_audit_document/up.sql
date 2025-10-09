-- Insert initial data into audit_document table
WITH doc_types AS (
    SELECT id,
        code
    FROM audit_document_mgmt
    WHERE category = 'document'
        AND year = 2025
        AND is_deleted = false
)
INSERT INTO audit_document (
        fname,
        fpath,
        type_id
    )
SELECT CASE
        WHEN code = 'audit_plan' THEN '稽核計畫文件.pdf'
        WHEN code = 'audit_summary' THEN '稽核提要文件.pdf'
        WHEN code = 'checklist_management' THEN '查檢表管理.pdf'
        WHEN code = 'technical_inspection_report' THEN '技術檢測填報項目.pdf'
        WHEN code = 'onsite_audit_score_sheet' THEN '實地稽核評分表.pdf'
        WHEN code = 'observer_session_score_weight' THEN '觀察員場次評分比重設定.pdf'
        WHEN code = 'committee_privacy_consent' THEN '稽核委員個資同意書.pdf'
        WHEN code = 'committee_nda' THEN '稽核委員保密切結書.pdf'
        WHEN code = 'observer_privacy_consent' THEN '觀察員個資同意書.pdf'
        WHEN code = 'observer_nda' THEN '觀察員保密切結書.pdf'
    END as fname,
    CASE
        WHEN code = 'audit_plan' THEN 'audit_document/audit_plan/2025/稽核計畫文件.pdf'
        WHEN code = 'audit_summary' THEN 'audit_document/audit_summary/2025/稽核提要文件.pdf'
        WHEN code = 'checklist_management' THEN 'audit_document/checklist_management/2025/查檢表管理.pdf'
        WHEN code = 'technical_inspection_report' THEN 'audit_document/technical_inspection_report/2025/技術檢測填報項目.pdf'
        WHEN code = 'onsite_audit_score_sheet' THEN 'audit_document/onsite_audit_score_sheet/2025/實地稽核評分表.pdf'
        WHEN code = 'observer_session_score_weight' THEN 'audit_document/observer_session_score_weight/2025/觀察員場次評分比重設定.pdf'
        WHEN code = 'committee_privacy_consent' THEN 'audit_document/committee_privacy_consent/2025/稽核委員個資同意書.pdf'
        WHEN code = 'committee_nda' THEN 'audit_document/committee_nda/2025/稽核委員保密切結書.pdf'
        WHEN code = 'observer_privacy_consent' THEN 'audit_document/observer_privacy_consent/2025/觀察員個資同意書.pdf'
        WHEN code = 'observer_nda' THEN 'audit_document/observer_nda/2025/觀察員保密切結書.pdf'
    END as fpath,
    id as type_id
FROM doc_types;