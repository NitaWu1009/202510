-- Drop the trigger first
DROP TRIGGER IF EXISTS "set_public_audit_document_mgmt_updated_at" ON "public"."audit_document_mgmt";
-- Drop the function
DROP FUNCTION IF EXISTS "public"."set_current_timestamp_updated_at"();
-- Drop the table
DROP TABLE IF EXISTS "public"."audit_document_mgmt";