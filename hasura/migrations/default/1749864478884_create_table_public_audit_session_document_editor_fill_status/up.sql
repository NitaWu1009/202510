CREATE TABLE "public"."audit_session_document_editor_fill_status" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" uuid NOT NULL, "audit_session_document_id" uuid NOT NULL, "fill_status" boolean, "editor_id" uuid NOT NULL, "editor_type" varchar NOT NULL, "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamptz, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), PRIMARY KEY ("id") , UNIQUE ("id"));COMMENT ON TABLE "public"."audit_session_document_editor_fill_status" IS E'稽核場次相關文件編輯者填寫狀態表';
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
CREATE TRIGGER "set_public_audit_session_document_editor_fill_status_updated_at"
BEFORE UPDATE ON "public"."audit_session_document_editor_fill_status"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_session_document_editor_fill_status_updated_at" ON "public"."audit_session_document_editor_fill_status"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
