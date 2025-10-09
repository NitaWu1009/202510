CREATE TABLE "public"."audit_categories" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "updated_by" varchar NOT NULL, "parent_id" uuid NOT NULL, "name" varchar NOT NULL, "description" text NOT NULL, "order" integer NOT NULL, "is_active" boolean NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("parent_id") REFERENCES "public"."authorities"("id") ON UPDATE no action ON DELETE no action);COMMENT ON TABLE "public"."audit_categories" IS E'稽核準則-類型(第一層)、篇(第二層)、章(第三層)';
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
CREATE TRIGGER "set_public_audit_categories_updated_at"
BEFORE UPDATE ON "public"."audit_categories"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_categories_updated_at" ON "public"."audit_categories"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
