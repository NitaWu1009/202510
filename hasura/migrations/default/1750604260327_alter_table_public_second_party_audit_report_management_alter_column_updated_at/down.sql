alter table "public"."second_party_audit_report_management" alter column "updated_at" drop not null;
ALTER TABLE "public"."second_party_audit_report_management" ALTER COLUMN "updated_at" TYPE timestamp without time zone;
