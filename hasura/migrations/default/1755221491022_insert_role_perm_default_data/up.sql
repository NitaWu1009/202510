-- 稽核委員行前填寫
INSERT INTO role_perm (role_id, perm_code)
VALUES ('235d049b-3198-402b-b7ea-e10fcc15d907', 'pre-audit-notification-all-all')
ON CONFLICT DO NOTHING;
