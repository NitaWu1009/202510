-- 稽核委員實地稽核
INSERT INTO role_perm (role_id, perm_code) VALUES
('cb6ad6c0-c85b-4f2b-b8a3-3d18809fb914', 'onsite-audit-score-all-all')
ON CONFLICT DO NOTHING;