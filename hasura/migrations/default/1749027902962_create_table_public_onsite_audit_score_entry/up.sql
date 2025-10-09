CREATE TABLE "public"."onsite_audit_score_entry" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "item_id" uuid NOT NULL, "audit_session_id" uuid NOT NULL, "member_id" uuid NOT NULL, "score" integer, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("item_id") REFERENCES "public"."onsite_audit_score_item"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."onsite_audit_score_entry" IS E'實地稽核評分表小項分數';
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
CREATE TRIGGER "set_public_onsite_audit_score_entry_updated_at"
BEFORE UPDATE ON "public"."onsite_audit_score_entry"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_onsite_audit_score_entry_updated_at" ON "public"."onsite_audit_score_entry"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
