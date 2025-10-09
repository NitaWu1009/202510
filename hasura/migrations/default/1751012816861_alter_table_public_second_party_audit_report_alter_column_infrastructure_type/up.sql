ALTER TABLE "public"."second_party_audit_report" ALTER COLUMN "infrastructure_type" TYPE uuid[];
alter table "public"."second_party_audit_report" rename column "infrastructure_type" to "ci_domain_type";
