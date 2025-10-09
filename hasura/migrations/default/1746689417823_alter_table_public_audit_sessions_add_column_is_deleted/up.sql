alter table "public"."audit_sessions" add column "is_deleted" boolean
 not null default 'false';
