CREATE TABLE "public"."checklist_entry" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" uuid NOT NULL, "checklist_item_id" uuid NOT NULL, "checklist_result" integer, "checklist_reason" varchar, "checklist_record" varchar, "created_at" timestamp NOT NULL DEFAULT now(), "updated_at" timestamp NOT NULL DEFAULT now(), "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamp, "fill_status" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("checklist_item_id") REFERENCES "public"."checklist_item"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."checklist_entry" IS E'查檢表資料';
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
CREATE TRIGGER "set_public_checklist_entry_updated_at"
BEFORE UPDATE ON "public"."checklist_entry"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_checklist_entry_updated_at" ON "public"."checklist_entry"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
