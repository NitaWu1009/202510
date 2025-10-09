CREATE EXTENSION IF NOT EXISTS pgcrypto;
alter table "public"."audit_logs" add column "id" uuid
 not null default gen_random_uuid();
