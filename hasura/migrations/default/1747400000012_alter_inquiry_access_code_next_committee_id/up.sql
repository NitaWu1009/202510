ALTER TABLE "public"."inquiry_access_code" ADD COLUMN "committee_id" uuid NULL;

ALTER TABLE "public"."inquiry_access_code"
  ADD CONSTRAINT "inquiry_access_code_committee_id_fkey"
  FOREIGN KEY ("committee_id")
  REFERENCES "public"."committee"("id") ON UPDATE CASCADE ON DELETE CASCADE;