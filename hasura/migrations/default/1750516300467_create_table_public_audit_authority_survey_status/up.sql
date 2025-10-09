CREATE TABLE "public"."audit_authority_survey_status" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_seesion_document_id" uuid NOT NULL, "authority_name" varchar NOT NULL, "location" varchar NOT NULL, "department" varchar NOT NULL, "computer_numbers" integer NOT NULL, "core_system_name" varchar NOT NULL, "admin_access_core_system_location" varchar NOT NULL, "domain_server_location" varchar NOT NULL, "admin_domain_server_access_location" varchar NOT NULL, "created_at" Timestamp NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT false, PRIMARY KEY ("id") , FOREIGN KEY ("audit_seesion_document_id") REFERENCES "public"."audit_session_documents"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."audit_authority_survey_status" IS E'受稽機關現況調查表';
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
CREATE TRIGGER "set_public_audit_authority_survey_status_updated_at"
BEFORE UPDATE ON "public"."audit_authority_survey_status"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_authority_survey_status_updated_at" ON "public"."audit_authority_survey_status"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
