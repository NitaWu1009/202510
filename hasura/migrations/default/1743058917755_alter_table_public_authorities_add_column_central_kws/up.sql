alter table "public"."authorities" add column "central_kws" jsonb
 not null default jsonb_build_array();
