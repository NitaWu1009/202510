INSERT INTO permissions (code, "group", label, type, page, "order", action, group_order) VALUES
('audit-session-fill-all-all', 'audit-session-fill', '全部', 'all', '受稽機關填寫', 0, 'all', 18);

UPDATE permissions SET group_order = 19 WHERE code = 'audit-focus-generator-all-all';
UPDATE permissions SET group_order = 20 WHERE code = 'pre-audit-notification-all-all';
UPDATE permissions SET group_order = 21 WHERE code = 'technical-inspection-fill-all-all';
UPDATE permissions SET group_order = 22 WHERE code = 'onsite-audit-score-all-all';
UPDATE permissions SET group_order = 23 WHERE code = 'observer-audit-document-fill-all-all';
UPDATE permissions SET group_order = 24 WHERE code = 'observation-audit-document-fill-all-all';
UPDATE permissions SET group_order = 25 WHERE code = 'audit-report-generator-all-all';
UPDATE permissions SET group_order = 26 WHERE code = 'audit-process-all-all';
UPDATE permissions SET group_order = 27 WHERE code = 'audit-process-fill-all-all';
UPDATE permissions SET group_order = 28 WHERE code = 'audit-process-higher-review-all-all';
UPDATE permissions SET group_order = 29 WHERE code = 'audit-process-central-review-all-all';
UPDATE permissions SET group_order = 30 WHERE code = 'audit-statistic-generator-all-all';
UPDATE permissions SET group_order = 31 WHERE code = 'authorities-management-all-all';
UPDATE permissions SET group_order = 32 WHERE code = 'mail-management-all-all';
UPDATE permissions SET group_order = 33 WHERE code = 'user-management-all-all';
UPDATE permissions SET group_order = 34 WHERE code = 'role-management-all-all';
UPDATE permissions SET group_order = 35 WHERE code = 'logs-all-all';
