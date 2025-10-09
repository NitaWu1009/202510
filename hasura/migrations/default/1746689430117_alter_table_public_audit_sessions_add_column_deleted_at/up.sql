alter table "public"."audit_sessions" add column "deleted_at" timestamptz
 not null;
