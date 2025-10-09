CREATE TABLE "public"."recommender_next_committees" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "name" varchar NOT NULL, "authority_id" uuid NOT NULL, "job_title" text NOT NULL, "phone_number" varchar NOT NULL, "email" text NOT NULL, "expertise" text NOT NULL, "comment" text, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "committee_inquiry_id" uuid NOT NULL, "is_selected" boolean NOT NULL DEFAULT false, "next_committee_id" uuid NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("committee_inquiry_id") REFERENCES "public"."committee_inquiries"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("next_committee_id") REFERENCES "public"."next_committees"("id") ON UPDATE no action ON DELETE set null);COMMENT ON TABLE "public"."recommender_next_committees" IS E'下屆稽核委員推薦資料';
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
CREATE TRIGGER "set_public_recommender_next_committees_updated_at"
BEFORE UPDATE ON "public"."recommender_next_committees"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_recommender_next_committees_updated_at" ON "public"."recommender_next_committees"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
