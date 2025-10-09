CREATE TABLE "public"."phrases" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "code" varchar NOT NULL, "name" varchar NOT NULL, "order" integer NOT NULL, "is_active" boolean NOT NULL DEFAULT true, "updated_by" varchar NOT NULL, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), PRIMARY KEY ("id") );COMMENT ON TABLE "public"."phrases" IS E'儲存常用的片語';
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
CREATE TRIGGER "set_public_phrases_updated_at"
BEFORE UPDATE ON "public"."phrases"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_phrases_updated_at" ON "public"."phrases"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
