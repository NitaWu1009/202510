-- 稽核委員推薦人
INSERT INTO role_perm (role_id, perm_code) VALUES
('f802db7b-b637-4e5a-9c2e-e9111010ad09', 'committee-management-page-page'),
('f802db7b-b637-4e5a-9c2e-e9111010ad09', 'committee-management-read-read'),
('f802db7b-b637-4e5a-9c2e-e9111010ad09', 'committee-management-update-update');
-- 被推薦的稽核委員
INSERT INTO role_perm (role_id, perm_code) VALUES
('ba827cf5-d367-4891-8682-a140fb9debaa', 'committee-management-page-page'),
('ba827cf5-d367-4891-8682-a140fb9debaa', 'committee-management-read-read'),
('ba827cf5-d367-4891-8682-a140fb9debaa', 'committee-management-update-update'),
('ba827cf5-d367-4891-8682-a140fb9debaa', 'committee-management-update-upload'),
('ba827cf5-d367-4891-8682-a140fb9debaa', 'committee-management-read-download');
-- 被詢問場次的稽核委員
INSERT INTO role_perm (role_id, perm_code) VALUES
('c02fdd5a-5adc-4c5f-8c13-4214dd241c64', 'audit-session-management-page-page'),
('c02fdd5a-5adc-4c5f-8c13-4214dd241c64', 'audit-session-management-read-read'),
('c02fdd5a-5adc-4c5f-8c13-4214dd241c64', 'audit-session-management-update-update');
-- 觀察員推薦人
INSERT INTO role_perm (role_id, perm_code) VALUES
('bb07d967-4f53-4609-b1bc-1b2449241b95', 'observer-management-page-page'),
('bb07d967-4f53-4609-b1bc-1b2449241b95', 'observer-management-read-read'),
('bb07d967-4f53-4609-b1bc-1b2449241b95', 'observer-management-update-update');
-- 被推薦的觀察員
INSERT INTO role_perm (role_id, perm_code) VALUES
('fe90d89d-5a50-4222-87b0-fadcf0a5db4d', 'observer-management-page-page'),
('fe90d89d-5a50-4222-87b0-fadcf0a5db4d', 'observer-management-read-read'),
('fe90d89d-5a50-4222-87b0-fadcf0a5db4d', 'observer-management-update-update'),
('fe90d89d-5a50-4222-87b0-fadcf0a5db4d', 'observer-management-update-upload'),
('fe90d89d-5a50-4222-87b0-fadcf0a5db4d', 'observer-management-read-download');
-- 被詢問場次的觀察員
INSERT INTO role_perm (role_id, perm_code) VALUES
('ed661d27-a49d-4879-85a9-7bb5b3915b88', 'audit-session-management-page-page'),
('ed661d27-a49d-4879-85a9-7bb5b3915b88', 'audit-session-management-read-read'),
('ed661d27-a49d-4879-85a9-7bb5b3915b88', 'audit-session-management-update-update');
