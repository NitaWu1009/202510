-- Drop the foreign key constraint
ALTER TABLE "public"."audit_document" DROP CONSTRAINT IF EXISTS "fk_audit_document_mgmt";
-- Add back the old columns
ALTER TABLE "public"."audit_document"
ADD COLUMN "type" bpchar;
-- Update the type values based on the type_id
UPDATE "public"."audit_document" ad
SET type = adm.code::bpchar
FROM "public"."audit_document_mgmt" adm
WHERE adm.id = ad.type_id;
-- Make type NOT NULL after data migration
ALTER TABLE "public"."audit_document"
ALTER COLUMN "type"
SET NOT NULL;
-- Add back taiwan_year column
ALTER TABLE "public"."audit_document"
ADD COLUMN "taiwan_year" integer;
-- Drop the type_id column
ALTER TABLE "public"."audit_document" DROP COLUMN "type_id";
-- Restore original column comments
COMMENT ON COLUMN "public"."audit_document"."taiwan_year" IS '民國年';
COMMENT ON COLUMN "public"."audit_document"."type" IS '類型（audit_plan, audit_summary, observer_privacy_consent, observer_nda, committee_privacy_consent, committee_nda）';