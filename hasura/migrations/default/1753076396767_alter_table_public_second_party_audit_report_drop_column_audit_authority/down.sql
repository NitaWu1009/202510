comment on column "public"."second_party_audit_report"."audit_authority" is E'第二方稽核報告';
alter table "public"."second_party_audit_report" alter column "audit_authority" drop not null;
alter table "public"."second_party_audit_report" add column "audit_authority" uuid;
