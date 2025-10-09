ALTER TABLE "public"."second_party_audit_report" ALTER COLUMN "audit_authority_id" TYPE uuid[];
comment on column "public"."second_party_audit_report"."audit_authority_id" is E'受稽機關id';
