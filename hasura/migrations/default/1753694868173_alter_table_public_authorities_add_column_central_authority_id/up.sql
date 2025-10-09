CREATE EXTENSION IF NOT EXISTS pgcrypto;
alter table "public"."authorities" add column "central_authority_id" uuid
 null default gen_random_uuid();
