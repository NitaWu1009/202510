CREATE TABLE "public"."auditor" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "authority_id" uuid NOT NULL, "name" varchar NOT NULL, "phone_number" bpchar NOT NULL, "mobile_number" bpchar NOT NULL, "email" varchar NOT NULL, "status" bpchar NOT NULL, "diet_type_id" uuid NOT NULL, "comments" text NOT NULL, "job_title" varchar NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE no action ON DELETE no action, FOREIGN KEY ("diet_type_id") REFERENCES "public"."phrases"("id") ON UPDATE no action ON DELETE no action);COMMENT ON TABLE "public"."auditor" IS E'稽核人員';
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
CREATE TRIGGER "set_public_auditor_updated_at"
BEFORE UPDATE ON "public"."auditor"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_auditor_updated_at" ON "public"."auditor"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
