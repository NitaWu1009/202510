alter table "public"."authorities" add column "highter" jsonb
 not null default jsonb_build_array();
