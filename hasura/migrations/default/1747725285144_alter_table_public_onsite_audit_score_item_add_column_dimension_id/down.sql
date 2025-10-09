-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- alter table "public"."onsite_audit_score_item" add column "dimension_id" uuid
--  not null;
ALTER TABLE "public"."onsite_audit_score_item" DROP COLUMN "dimension_id";
