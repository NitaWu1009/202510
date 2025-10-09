alter table "public"."audit_email" add column "content_params" jsonb
 null default jsonb_build_object();
