CREATE TABLE "public"."audit_group_setting" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "audit_group_id" uuid NOT NULL, "year" int2 NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("audit_group_id") REFERENCES "public"."phrases"("id") ON UPDATE no action ON DELETE no action, UNIQUE ("year", "audit_group_id"));COMMENT ON TABLE "public"."audit_group_setting" IS E'稽核組別管理統計';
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
CREATE TRIGGER "set_public_audit_group_setting_updated_at"
BEFORE UPDATE ON "public"."audit_group_setting"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_group_setting_updated_at" ON "public"."audit_group_setting"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
