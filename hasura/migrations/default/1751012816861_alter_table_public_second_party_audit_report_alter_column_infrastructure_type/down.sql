alter table "public"."second_party_audit_report" rename column "ci_domain_type" to "infrastructure_type";
ALTER TABLE "public"."second_party_audit_report" ALTER COLUMN "infrastructure_type" TYPE ARRAY;
