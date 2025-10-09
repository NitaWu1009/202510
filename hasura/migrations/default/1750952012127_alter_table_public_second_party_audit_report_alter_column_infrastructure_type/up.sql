ALTER TABLE "public"."second_party_audit_report" ALTER COLUMN "infrastructure_type" TYPE uuid[];
comment on column "public"."second_party_audit_report"."infrastructure_type" is E'所屬/所管/所監督機關(構)領域別';
