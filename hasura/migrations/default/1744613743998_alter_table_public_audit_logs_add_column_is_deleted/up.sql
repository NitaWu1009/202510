alter table "public"."audit_logs" add column "is_deleted" boolean
 not null default 'false';
