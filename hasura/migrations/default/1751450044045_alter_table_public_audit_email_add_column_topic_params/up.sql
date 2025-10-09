alter table "public"."audit_email" add column "topic_params" jsonb
 null default jsonb_build_object();
