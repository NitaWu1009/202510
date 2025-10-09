-- Add next_committee_id column to inquiry_access_code table
ALTER TABLE "public"."inquiry_access_code" ADD COLUMN "next_committee_id" uuid NULL;

-- Add foreign key constraint to next_committees table
ALTER TABLE "public"."inquiry_access_code"
  ADD CONSTRAINT "inquiry_access_code_next_committee_id_fkey"
  FOREIGN KEY ("next_committee_id")
  REFERENCES "public"."next_committees" ("id")
  ON UPDATE CASCADE
  ON DELETE SET NULL;