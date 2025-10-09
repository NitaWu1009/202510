-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- alter table "public"."audit_sessions" add column "audit_manager_id" uuid
--  null;
ALTER TABLE "public"."audit_sessions" DROP COLUMN "audit_manager_id";
