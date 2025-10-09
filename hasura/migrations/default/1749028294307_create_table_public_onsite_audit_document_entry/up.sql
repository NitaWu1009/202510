CREATE TABLE "public"."onsite_audit_document_entry" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_documents_id" uuid NOT NULL, "editor_id" uuid NOT NULL, "editor_type" varchar NOT NULL, "content_category" boolean DEFAULT False, "content" varchar, "note" varchar, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_documents_id") REFERENCES "public"."audit_session_documents"("id") ON UPDATE restrict ON DELETE restrict);COMMENT ON TABLE "public"."onsite_audit_document_entry" IS E'稽核評分表檢核表審查';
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
CREATE TRIGGER "set_public_onsite_audit_document_entry_updated_at"
BEFORE UPDATE ON "public"."onsite_audit_document_entry"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_onsite_audit_document_entry_updated_at" ON "public"."onsite_audit_document_entry"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
