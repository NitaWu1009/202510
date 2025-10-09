alter table "public"."second_party_audit_report_management" alter column "created_at" drop not null;
ALTER TABLE "public"."second_party_audit_report_management" ALTER COLUMN "created_at" TYPE timestamp without time zone;
