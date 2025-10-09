alter table "public"."authorities" alter column "parent_authority_id" set default gen_random_uuid();
