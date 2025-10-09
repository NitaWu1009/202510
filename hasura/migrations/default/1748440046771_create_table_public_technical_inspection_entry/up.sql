CREATE TABLE "public"."technical_inspection_entry" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "technical_inspection_item_id" uuid NOT NULL, "audit_session_document_id" uuid NOT NULL, "technical_inspection_suggesy" varchar, "technical_inspection_score" varchar, "fill_status" boolean NOT NULL DEFAULT False, "deleted_at" timestamp, "created_at" timestamp NOT NULL DEFAULT now(), "updated_at" timestamp NOT NULL DEFAULT now(), "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_document_id") REFERENCES "public"."audit_session_documents"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("technical_inspection_item_id") REFERENCES "public"."technical_inspection_item"("id") ON UPDATE restrict ON DELETE restrict);COMMENT ON TABLE "public"."technical_inspection_entry" IS E'技術檢驗表資料';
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
CREATE TRIGGER "set_public_technical_inspection_entry_updated_at"
BEFORE UPDATE ON "public"."technical_inspection_entry"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_technical_inspection_entry_updated_at" ON "public"."technical_inspection_entry"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
