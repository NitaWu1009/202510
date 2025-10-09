comment on column "public"."audit_logs"."audit_category_1_id" is E'稽核準則-修改歷程';
alter table "public"."audit_logs" alter column "audit_category_1_id" drop not null;
alter table "public"."audit_logs" add column "audit_category_1_id" uuid;
