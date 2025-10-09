UPDATE permissions
SET category = '智慧儀表板'
WHERE code IN ('dashboard-all-all');

UPDATE permissions
SET category = '資料檢索'
WHERE code IN ('data-search-all-all');

UPDATE permissions
SET category = '稽核準則管理'
WHERE code IN ('audit-all-all');

UPDATE permissions
SET category = '資料填報功能'
WHERE code IN ('second-party-audit-report-management-all-all', 'second-party-audit-report-all-all', 'cyber-attack-defense-exercise-management-all-all', 'cyber-attack-defense-exercise-all-all', 'social-engineering-exercise-management-all-all', 'social-engineering-exercise-all-all', 'ict-live-exercise-appeal-all-all', 'ict-live-exercise-review-all-all');


UPDATE permissions
SET category = '年度稽核管理'
WHERE code IN ('audit-session-management-all-all', 'auditor-management-all-all', 'committee-management-all-all', 'observer-management-all-all', 'audit-doc-management-all-all', 'audit-group-management-all-all');


UPDATE permissions
SET category = '稽核作業執行'
WHERE code IN ('audit-session-notification-all-all', 'audit-focus-generator-all-all', 'pre-audit-notification-all-all', 'technical-inspection-fill-all-all', 'onsite-audit-score-all-all', 'observer-audit-document-fill-all-all', 'observation-audit-document-fill-all-all', 'audit-report-generator-all-all');


UPDATE permissions
SET category = '稽核管考'
WHERE code IN ('audit-process-all-all', 'audit-process-fill-all-all', 'audit-process-higher-review-all-all', 'audit-process-central-review-all-all');


UPDATE permissions
SET category = '稽核報表產製'
WHERE code IN ('audit-statistic-generator-all-all');


UPDATE permissions
SET category = '機關管理'
WHERE code IN ('authorities-management-all-all');


UPDATE permissions
SET category = '通知信管理'
WHERE code IN ('mail-management-all-all');

UPDATE permissions
SET category = '權限管理'
WHERE code IN ('user-management-all-all', 'role-management-all-all');


UPDATE permissions
SET category = '軌跡記錄'
WHERE code IN ('logs-all-all');
