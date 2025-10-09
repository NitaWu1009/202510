CREATE TABLE "public"."audit_session_budget" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "audit_session_id" uuid NOT NULL, "committee_attendance_fee" integer NOT NULL, "committee_review_fee" integer NOT NULL, "committee_transportation_fee" integer NOT NULL, "committee_accommodation_fee" integer NOT NULL, "observer_transportation_fee" integer NOT NULL, "observer_accommodation_fee" integer NOT NULL, "other_workers_misc_fee" integer NOT NULL, "other_workers_transportation_fee" integer NOT NULL, "other_workers_accommodation_fee" integer NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict);COMMENT ON TABLE "public"."audit_session_budget" IS E'稽核場次預算';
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
CREATE TRIGGER "set_public_audit_session_budget_updated_at"
BEFORE UPDATE ON "public"."audit_session_budget"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_session_budget_updated_at" ON "public"."audit_session_budget"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
