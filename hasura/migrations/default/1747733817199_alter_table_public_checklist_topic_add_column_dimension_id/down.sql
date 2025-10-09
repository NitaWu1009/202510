-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- alter table "public"."checklist_topic" add column "dimension_id" uuid
--  not null;
ALTER TABLE "public"."checklist_topic" DROP COLUMN "dimension_id";
