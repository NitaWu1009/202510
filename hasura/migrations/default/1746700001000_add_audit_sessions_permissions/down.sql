DELETE FROM "public"."permissions" 
WHERE "code" IN (
  'audit-session-read-read',
  'audit-session-create-create',
  'audit-session-update-update',
  'audit-session-delete-delete'
);