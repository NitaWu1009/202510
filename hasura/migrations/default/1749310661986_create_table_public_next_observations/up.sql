CREATE TABLE "public"."next_observations" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "authority_id" UUID NOT NULL, "job_title" varchar NOT NULL, "is_selected" boolean NOT NULL DEFAULT False, "dimension_id" uuid NOT NULL, "is_ai_recommend" boolean NOT NULL DEFAULT False, "is_agree" boolean NOT NULL DEFAULT False, "observation_id" uuid, "year" integer NOT NULL, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "updated_by" varchar NOT NULL, "name" varchar NOT NULL DEFAULT '''', "email" varchar NOT NULL DEFAULT '''', "phone_number" varchar NOT NULL DEFAULT '''', "mobile_number" varchar, "observation_train_status_id" uuid, "division" varchar, "plate" varchar, "diet_type_id" uuid, "clothes_size_id" uuid, "begin_year" varchar, "is_educated" boolean NOT NULL DEFAULT False, "comments" text, "special_feedback" text, "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamptz, "train_status_updated_at" timestamptz NOT NULL DEFAULT now(), "committee_type_id" uuid, PRIMARY KEY ("id") , FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("clothes_size_id") REFERENCES "public"."clothes_size"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("committee_type_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("diet_type_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("dimension_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("observation_id") REFERENCES "public"."observations"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."next_observations" IS E'下一位觀摩人員表，用於記錄下一位觀摩人員的相關資訊';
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
CREATE TRIGGER "set_public_next_observations_updated_at"
BEFORE UPDATE ON "public"."next_observations"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_next_observations_updated_at" ON "public"."next_observations"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
