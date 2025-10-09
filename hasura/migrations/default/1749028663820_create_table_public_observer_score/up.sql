CREATE TABLE "public"."observer_score" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "member_id" uuid NOT NULL, "audit_session_id" uuid NOT NULL, "evaluator_id" uuid NOT NULL, "score" integer NOT NULL, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict);COMMENT ON TABLE "public"."observer_score" IS E'觀察員評分表';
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
CREATE TRIGGER "set_public_observer_score_updated_at"
BEFORE UPDATE ON "public"."observer_score"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_observer_score_updated_at" ON "public"."observer_score"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
