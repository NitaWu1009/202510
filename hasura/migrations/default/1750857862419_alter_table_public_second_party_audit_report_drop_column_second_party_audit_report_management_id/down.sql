comment on column "public"."second_party_audit_report"."second_party_audit_report_management_id" is E'第二方稽核報告';
alter table "public"."second_party_audit_report" alter column "second_party_audit_report_management_id" drop not null;
alter table "public"."second_party_audit_report" add column "second_party_audit_report_management_id" uuid;
