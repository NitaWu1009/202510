ALTER TABLE "public"."second_party_audit_report_management" ALTER COLUMN "updated_at" TYPE timestamptz;
alter table "public"."second_party_audit_report_management" alter column "updated_at" set not null;
