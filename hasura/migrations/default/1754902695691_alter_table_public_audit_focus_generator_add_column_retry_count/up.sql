alter table "public"."audit_focus_generator" add column "retry_count" varchar
 not null default '0';
