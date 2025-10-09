CREATE EXTENSION IF NOT EXISTS pgcrypto;
alter table "public"."authorities" add column "highter_authority_id" uuid
 null default gen_random_uuid();
