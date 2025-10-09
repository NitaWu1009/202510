CREATE TABLE "public"."audit_committee_advice_entries" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" UUID NOT NULL, "committee_id" uuid NOT NULL, "checklist_entry_id" UUID NOT NULL, "commettee_advice_record" text, "created_at" timestamp NOT NULL DEFAULT now(), "updated_at" timestamp NOT NULL DEFAULT now(), "deleted_at" timestamp, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , UNIQUE ("id"));COMMENT ON TABLE "public"."audit_committee_advice_entries" IS E'書面審核委員填寫';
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
CREATE TRIGGER "set_public_audit_committee_advice_entries_updated_at"
BEFORE UPDATE ON "public"."audit_committee_advice_entries"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_committee_advice_entries_updated_at" ON "public"."audit_committee_advice_entries"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
