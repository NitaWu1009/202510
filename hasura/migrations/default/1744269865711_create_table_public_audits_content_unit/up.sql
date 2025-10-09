CREATE TABLE "public"."audits_content_unit" ("created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "audit_logs_id" uuid NOT NULL, "id" uuid NOT NULL DEFAULT gen_random_uuid(), "parent_id" uuid NOT NULL, "level" varchar NOT NULL, "code" varchar, "name" varchar NOT NULL, "order" integer NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("audit_logs_id") REFERENCES "public"."audit_logs"("id") ON UPDATE no action ON DELETE cascade);COMMENT ON TABLE "public"."audits_content_unit" IS E'文本';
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
CREATE TRIGGER "set_public_audits_content_unit_updated_at"
BEFORE UPDATE ON "public"."audits_content_unit"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audits_content_unit_updated_at" ON "public"."audits_content_unit"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
