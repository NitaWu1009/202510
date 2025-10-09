CREATE TABLE "public"."social_engineering_exercise" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "social_engineering_exercise_management_id" uuid NOT NULL, "exercise_overview" varchar, "social_engineering_exercise_start_date" date, "social_engineering_exercise_end_date" date, "exercise_criteria" boolean, "group_a_count" integer, "group_b_count" integer, "group_c_count" integer, "group_d_count" integer, "exercise_review" varchar, "exercise_additional_suggestion" varchar, "fill_status" boolean NOT NULL DEFAULT false, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT false, "exercise_attachment_description" varchar, "social_engineering_exercise_attachment_id" uuid, PRIMARY KEY ("id") , UNIQUE ("id"));COMMENT ON TABLE "public"."social_engineering_exercise" IS E'社交工程演練資料';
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
CREATE TRIGGER "set_public_social_engineering_exercise_updated_at"
BEFORE UPDATE ON "public"."social_engineering_exercise"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_social_engineering_exercise_updated_at" ON "public"."social_engineering_exercise"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
