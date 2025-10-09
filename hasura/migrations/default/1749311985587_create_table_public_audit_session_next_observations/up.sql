CREATE TABLE "public"."audit_session_next_observations" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" UUID NOT NULL, "next_observations_id" uuid NOT NULL, "is_attend" boolean NOT NULL DEFAULT False, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("next_observations_id") REFERENCES "public"."next_observations"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"), UNIQUE ("audit_session_id", "next_observations_id"));COMMENT ON TABLE "public"."audit_session_next_observations" IS E'稽核場次的觀摩人員';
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
CREATE TRIGGER "set_public_audit_session_next_observations_updated_at"
BEFORE UPDATE ON "public"."audit_session_next_observations"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_session_next_observations_updated_at" ON "public"."audit_session_next_observations"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
