CREATE TABLE "public"."social_engineering_exercise_management" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "social_engineering_yeal" integer NOT NULL, "authority_id" uuid NOT NULL, "authority_type" varchar NOT NULL, "authority_name" varchar NOT NULL, "send_mail_at" timestamptz NOT NULL, "last_filled_date" date, "expected_fill_count" integer NOT NULL, "actual_fill_count" integer NOT NULL, "is_fully_completed" boolean NOT NULL DEFAULT false, "fill_start_date" date NOT NULL, "fill_end_date" date NOT NULL, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT false, PRIMARY KEY ("id") , FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."social_engineering_exercise_management" IS E'社交工程演練';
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
CREATE TRIGGER "set_public_social_engineering_exercise_management_updated_at"
BEFORE UPDATE ON "public"."social_engineering_exercise_management"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_social_engineering_exercise_management_updated_at" ON "public"."social_engineering_exercise_management"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
