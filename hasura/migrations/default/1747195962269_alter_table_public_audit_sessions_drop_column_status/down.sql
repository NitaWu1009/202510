comment on column "public"."audit_sessions"."status" is E'稽核場次';
alter table "public"."audit_sessions" alter column "status" set default ''draft'::text';
alter table "public"."audit_sessions" alter column "status" drop not null;
alter table "public"."audit_sessions" add column "status" text;
