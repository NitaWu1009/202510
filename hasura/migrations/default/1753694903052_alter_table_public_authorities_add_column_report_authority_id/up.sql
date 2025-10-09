CREATE EXTENSION IF NOT EXISTS pgcrypto;
alter table "public"."authorities" add column "report_authority_id" uuid
 null default gen_random_uuid();
