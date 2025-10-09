CREATE TABLE "public"."ict_live_exercise_appeal_review_status" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_result" integer NOT NULL DEFAULT 0, "audit_comment" text, "audit_date" date NOT NULL DEFAULT now(), "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamptz, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), PRIMARY KEY ("id") , UNIQUE ("id"));COMMENT ON TABLE "public"."ict_live_exercise_appeal_review_status" IS E'資通系統實兵演練申訴書審核狀態';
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
CREATE TRIGGER "set_public_ict_live_exercise_appeal_review_status_updated_at"
BEFORE UPDATE ON "public"."ict_live_exercise_appeal_review_status"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_ict_live_exercise_appeal_review_status_updated_at" ON "public"."ict_live_exercise_appeal_review_status"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
