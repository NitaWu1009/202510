INSERT INTO permissions (code, "group", label, type, page, "order", action, group_order) VALUES
('audit-session-management-page-page', 'audit-session-management', '頁面', 'page', '稽核場次管理', 1, 'page', 11),
('audit-session-management-read-read', 'audit-session-management', '查看', 'read', '稽核場次管理', 2, 'read', 11),
('audit-session-management-update-update', 'audit-session-management', '編輯', 'update', '稽核場次管理', 4, 'update', 11);

INSERT INTO permissions (code, "group", label, type, page, "order", action, group_order) VALUES
('committee-management-page-page', 'committee-management', '頁面', 'page', '稽核委員管理', 1, 'page', 13),
('committee-management-read-read', 'committee-management', '查看', 'read', '稽核委員管理', 2, 'read', 13),
('committee-management-update-update', 'committee-management', '編輯', 'update', '稽核委員管理', 4, 'update', 13),
('committee-management-update-upload', 'committee-management', '上傳', 'update', '稽核委員管理', 5, 'upload', 13),
('committee-management-read-download', 'committee-management', '下載', 'read', '稽核委員管理', 6, 'download', 13);

INSERT INTO permissions (code, "group", label, type, page, "order", action, group_order) VALUES
('observer-management-page-page', 'observer-management', '頁面', 'page', '稽核觀察員管理', 1, 'page', 14),
('observer-management-read-read', 'observer-management', '查看', 'read', '稽核觀察員管理', 2, 'read', 14),
('observer-management-update-update', 'observer-management', '編輯', 'update', '稽核觀察員管理', 4, 'update', 14),
('observer-management-update-upload', 'observer-management', '上傳', 'update', '稽核觀察員管理', 5, 'upload', 14),
('observer-management-read-download', 'observer-management', '下載', 'read', '稽核觀察員管理', 6, 'download', 14);
