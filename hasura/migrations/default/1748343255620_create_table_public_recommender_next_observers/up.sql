CREATE TABLE "public"."recommender_next_observers" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "name" text NOT NULL, "authority_id" uuid NOT NULL, "job_title" text NOT NULL, "phone_number" varchar NOT NULL, "is_security_person" boolean NOT NULL, "security_category" text NOT NULL, "years_of_security_experience" text NOT NULL, "years_of_security_audit" integer NOT NULL, "certificates" text NOT NULL, "dimension_id" uuid NOT NULL, "next_observer_id" uuid NOT NULL, "recommended_inquiry_id" uuid NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("next_observer_id") REFERENCES "public"."next_observers"("id") ON UPDATE no action ON DELETE set null, FOREIGN KEY ("recommended_inquiry_id") REFERENCES "public"."recommender_inquiries"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict);COMMENT ON TABLE "public"."recommender_next_observers" IS E'推薦觀察員';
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
CREATE TRIGGER "set_public_recommender_next_observers_updated_at"
BEFORE UPDATE ON "public"."recommender_next_observers"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_recommender_next_observers_updated_at" ON "public"."recommender_next_observers"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
