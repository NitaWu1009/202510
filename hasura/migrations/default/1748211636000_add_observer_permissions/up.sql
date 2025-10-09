INSERT INTO "public"."permissions" ("code", "group", "label", "type", "page", "action", "group_order", "order") VALUES
('observer-create-import', 'observer', '匯入', 'create', '觀察員管理', 'upsert', 5, 3),
('observer-read-export', 'observer', '匯出', 'read', '觀察員管理', 'read', 5, 4);
