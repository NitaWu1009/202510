alter table "public"."audit_logs" add column "revision_date" date
 not null default now();
