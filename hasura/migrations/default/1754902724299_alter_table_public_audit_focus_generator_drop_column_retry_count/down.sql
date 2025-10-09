comment on column "public"."audit_focus_generator"."retry_count" is E'稽核重點產製';
alter table "public"."audit_focus_generator" alter column "retry_count" set default ''0'::character varying';
alter table "public"."audit_focus_generator" alter column "retry_count" drop not null;
alter table "public"."audit_focus_generator" add column "retry_count" varchar;
