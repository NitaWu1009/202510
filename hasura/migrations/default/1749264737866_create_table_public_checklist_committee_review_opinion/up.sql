CREATE TABLE "public"."checklist_committee_review_opinion" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" uuid NOT NULL, "committee_id" uuid NOT NULL, "review_opinion" json NOT NULL DEFAULT json_build_array(), "checklist_entry_id" uuid NOT NULL, "filled_status" boolean NOT NULL DEFAULT False, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz NOT NULL, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("checklist_entry_id") REFERENCES "public"."checklist_entry"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"), UNIQUE ("checklist_entry_id"));COMMENT ON TABLE "public"."checklist_committee_review_opinion" IS E'行前通知-稽核委員書審意見';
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
CREATE TRIGGER "set_public_checklist_committee_review_opinion_updated_at"
BEFORE UPDATE ON "public"."checklist_committee_review_opinion"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_checklist_committee_review_opinion_updated_at" ON "public"."checklist_committee_review_opinion"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
