CREATE TABLE "public"."feedback_forms" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" uuid NOT NULL, "audit_flow_advice" text, "experience_help" text, "other_advice" text, "editor_id" uuid NOT NULL, "editor_type" varchar NOT NULL, "is_deleted" boolean NOT NULL DEFAULT False, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, PRIMARY KEY ("id") , UNIQUE ("id"));COMMENT ON TABLE "public"."feedback_forms" IS E'觀察員＆觀摩人員稽核場次心得回饋表';
CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"()
RETURNS TRIGGER AS $$
DECLARE
  _new record;
BEGIN
  _new := NEW;
  _new."updated_at" = NOW();
  RETURN _new;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER "set_public_feedback_forms_updated_at"
BEFORE UPDATE ON "public"."feedback_forms"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_feedback_forms_updated_at" ON "public"."feedback_forms"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
