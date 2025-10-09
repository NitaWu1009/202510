INSERT INTO "public"."permissions" ("code", "group", "label", "type", "page", "action", "group_order", "order") VALUES
('audit-session-read-read', 'audit-session', '查詢', 'read', '稽核場次管理', 'read', 30, 1),
('audit-session-create-create', 'audit-session', '新增', 'create', '稽核場次管理', 'create', 30, 2),
('audit-session-update-update', 'audit-session', '修改', 'update', '稽核場次管理', 'update', 30, 3),
('audit-session-delete-delete', 'audit-session', '刪除', 'delete', '稽核場次管理', 'delete', 30, 4);