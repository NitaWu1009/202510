comment on column "public"."audit_logs"."id" is E'稽核準則-修改歷程';
alter table "public"."audit_logs" alter column "id" set default nextval('audit_logs_id_seq'::regclass);
alter table "public"."audit_logs" alter column "id" drop not null;
alter table "public"."audit_logs" add column "id" int4;
