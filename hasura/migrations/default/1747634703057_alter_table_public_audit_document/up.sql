-- First, add the new type_id column
ALTER TABLE "public"."audit_document"
ADD COLUMN "type_id" uuid;
-- Update the type_id based on the existing type values
UPDATE "public"."audit_document" ad
SET type_id = adm.id
FROM "public"."audit_document_mgmt" adm
WHERE adm.code = ad.type::text
    AND adm.category = 'document';
-- Make type_id NOT NULL after data migration
ALTER TABLE "public"."audit_document"
ALTER COLUMN "type_id"
SET NOT NULL;
-- Drop the old type column
ALTER TABLE "public"."audit_document" DROP COLUMN "type";
-- Drop the old taiwan_year column
ALTER TABLE "public"."audit_document" DROP COLUMN "taiwan_year";
-- Add foreign key constraint
ALTER TABLE "public"."audit_document"
ADD CONSTRAINT "fk_audit_document_mgmt" FOREIGN KEY ("type_id") REFERENCES "public"."audit_document_mgmt"("id");
-- Update column comments
COMMENT ON COLUMN "public"."audit_document"."created_at" IS '建立時間';
COMMENT ON COLUMN "public"."audit_document"."updated_at" IS '更新時間';
COMMENT ON COLUMN "public"."audit_document"."fname" IS '檔案名稱';
COMMENT ON COLUMN "public"."audit_document"."fpath" IS '檔案路徑';
COMMENT ON COLUMN "public"."audit_document"."is_deleted" IS '是否被刪除';
COMMENT ON COLUMN "public"."audit_document"."deleted_at" IS '刪除時間';
COMMENT ON COLUMN "public"."audit_document"."type_id" IS '稽核文件類型 ID';