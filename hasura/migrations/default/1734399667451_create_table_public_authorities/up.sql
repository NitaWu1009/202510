CREATE TABLE "public"."authorities" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "updated_by" varchar NOT NULL, "is_active" boolean NOT NULL DEFAULT true, "order" int NOT NULL, "name" bpchar NOT NULL, "parent_id" uuid NOT NULL, PRIMARY KEY ("id") );COMMENT ON TABLE "public"."authorities" IS E'機關名稱、上級機關、中央目的事業主管機關的從屬關係';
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
CREATE TRIGGER "set_public_authorities_updated_at"
BEFORE UPDATE ON "public"."authorities"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_authorities_updated_at" ON "public"."authorities"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
