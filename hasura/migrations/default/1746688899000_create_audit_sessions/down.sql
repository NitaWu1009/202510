-- Drop indexes
DROP INDEX IF EXISTS "public"."audit_sessions_on_site_audit_date_idx";
DROP INDEX IF EXISTS "public"."audit_sessions_status_idx";
DROP INDEX IF EXISTS "public"."audit_sessions_audit_category_id_idx";
DROP INDEX IF EXISTS "public"."audit_sessions_authority_id_idx";

-- Drop trigger
DROP TRIGGER IF EXISTS "set_public_audit_sessions_updated_at" ON "public"."audit_sessions";

-- Drop the table
DROP TABLE IF EXISTS "public"."audit_sessions";