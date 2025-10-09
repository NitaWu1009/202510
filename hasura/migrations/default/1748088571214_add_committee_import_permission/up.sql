-- Add committee-create-import permission
INSERT INTO "public"."permissions" ("code", "group", "label", "type", "page", "action", "group_order", "order") VALUES
('committee-create-import', 'committee', '匯入', 'create', '稽核委員管理', 'write', 6, 5);