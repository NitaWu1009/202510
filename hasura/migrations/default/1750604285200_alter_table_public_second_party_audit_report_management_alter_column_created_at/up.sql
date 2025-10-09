ALTER TABLE "public"."second_party_audit_report_management" ALTER COLUMN "created_at" TYPE timestamptz;
alter table "public"."second_party_audit_report_management" alter column "created_at" set not null;
