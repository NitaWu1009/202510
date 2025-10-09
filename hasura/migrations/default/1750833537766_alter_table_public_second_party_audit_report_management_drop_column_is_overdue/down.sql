comment on column "public"."second_party_audit_report_management"."is_overdue" is E'第二方稽核報告管理';
alter table "public"."second_party_audit_report_management" alter column "is_overdue" set default false;
alter table "public"."second_party_audit_report_management" alter column "is_overdue" drop not null;
alter table "public"."second_party_audit_report_management" add column "is_overdue" bool;
