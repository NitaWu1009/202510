ALTER TABLE "public"."inquiry_access_code" DROP CONSTRAINT IF EXISTS "inquiry_access_code_committee_id_fkey";
ALTER TABLE "public"."inquiry_access_code" DROP COLUMN IF EXISTS "committee_id";