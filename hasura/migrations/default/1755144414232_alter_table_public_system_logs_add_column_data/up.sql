alter table "public"."system_logs" add column "data" jsonb
 null default jsonb_build_object();
