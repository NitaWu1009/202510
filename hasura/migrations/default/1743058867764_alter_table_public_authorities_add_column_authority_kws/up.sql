alter table "public"."authorities" add column "authority_kws" jsonb
 not null default jsonb_build_array();
