-- Remove committee-create-import permission
DELETE FROM "public"."permissions" WHERE "code" IN ('committee-create-import');