-- Drop foreign key constraints first
ALTER TABLE "public"."inquiry_access_code" DROP CONSTRAINT IF EXISTS "inquiry_access_code_next_observer_id_fkey";

-- Drop columns
ALTER TABLE "public"."inquiry_access_code" DROP COLUMN IF EXISTS "next_observer_id";

-- Drop tables in reverse order of creation
DROP TABLE IF EXISTS "public"."next_observer_session_inquiries";
DROP TABLE IF EXISTS "public"."next_committee_session_inquiries";
