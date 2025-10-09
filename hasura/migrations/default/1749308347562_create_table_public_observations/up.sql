CREATE TABLE "public"."observations" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "authority_id" uuid NOT NULL, "name" varchar NOT NULL, "job_title" varchar NOT NULL, "phone_number" varchar NOT NULL, "mobile_number" varchar, "email" varchar NOT NULL, "dimension_id" uuid, "division" varchar, "plate" varchar, "diet_type_id" uuid, "clothes_size_id" uuid, "observation_train_status_id" uuid, "begin_year" varchar, "is_educated" boolean, "comments" text, "special_feedback" text, "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamptz, "train_status_updated_at" timestamptz NOT NULL DEFAULT now(), "committee_type_id" uuid, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), PRIMARY KEY ("id") , FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("clothes_size_id") REFERENCES "public"."clothes_size"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("committee_type_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("diet_type_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("dimension_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."observations" IS E'觀摩人員';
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
CREATE TRIGGER "set_public_observations_updated_at"
BEFORE UPDATE ON "public"."observations"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_observations_updated_at" ON "public"."observations"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
