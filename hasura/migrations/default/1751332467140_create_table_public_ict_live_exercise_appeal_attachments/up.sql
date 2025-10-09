CREATE TABLE "public"."ict_live_exercise_appeal_attachments" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "ict_live_exercise_appeal_id" uuid NOT NULL, "fname" text NOT NULL, "fpath" text NOT NULL, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" Timestamp NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , UNIQUE ("id"));COMMENT ON TABLE "public"."ict_live_exercise_appeal_attachments" IS E'資通系統實兵演練申訴書附件';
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
CREATE TRIGGER "set_public_ict_live_exercise_appeal_attachments_updated_at"
BEFORE UPDATE ON "public"."ict_live_exercise_appeal_attachments"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_ict_live_exercise_appeal_attachments_updated_at" ON "public"."ict_live_exercise_appeal_attachments"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
