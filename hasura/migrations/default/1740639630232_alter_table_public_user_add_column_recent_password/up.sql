alter table "public"."user" add column "recent_password" jsonb
 not null default jsonb_build_array();
