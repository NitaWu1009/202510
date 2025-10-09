alter table "public"."audit_logs" add column "created_at" timestamptz
 not null default now();
