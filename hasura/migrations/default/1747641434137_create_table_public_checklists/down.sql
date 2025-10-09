DROP TRIGGER IF EXISTS "set_public_checklist_updated_at" ON "public"."checklist";
DROP FUNCTION IF EXISTS "public"."set_current_timestamp_updated_at"();
DROP TABLE IF EXISTS "public"."checklist";