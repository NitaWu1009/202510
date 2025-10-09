ALTER TABLE "public"."second_party_audit_report" ALTER COLUMN "ci_domain_type" TYPE uuid[];
alter table "public"."second_party_audit_report" alter column "ci_domain_type" drop not null;
