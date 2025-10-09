-- Remove foreign key constraint
ALTER TABLE "public"."inquiry_access_code" DROP CONSTRAINT IF EXISTS "inquiry_access_code_next_committee_id_fkey";

-- Drop the next_committee_id column
ALTER TABLE "public"."inquiry_access_code" DROP COLUMN IF EXISTS "next_committee_id";