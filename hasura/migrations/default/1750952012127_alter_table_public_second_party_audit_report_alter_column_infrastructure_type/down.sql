comment on column "public"."second_party_audit_report"."infrastructure_type" is NULL;
ALTER TABLE "public"."second_party_audit_report" ALTER COLUMN "infrastructure_type" TYPE ARRAY;
