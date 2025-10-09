alter table "public"."audit_focus_generator" add column "retry_count" integer
 not null default '0';
