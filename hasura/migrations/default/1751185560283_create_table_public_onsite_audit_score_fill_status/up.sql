CREATE TABLE "public"."onsite_audit_score_fill_status" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" uuid NOT NULL, "user_id" uuid NOT NULL, "user_type" varchar NOT NULL, "fill_status" boolean NOT NULL DEFAULT false, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT false, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict);COMMENT ON TABLE "public"."onsite_audit_score_fill_status" IS E'稽核發現填寫表的用戶填寫狀態';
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
CREATE TRIGGER "set_public_onsite_audit_score_fill_status_updated_at"
BEFORE UPDATE ON "public"."onsite_audit_score_fill_status"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_onsite_audit_score_fill_status_updated_at" ON "public"."onsite_audit_score_fill_status"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
