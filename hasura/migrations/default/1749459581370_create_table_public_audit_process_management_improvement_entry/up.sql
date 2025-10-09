CREATE TABLE "public"."audit_process_management_improvement_entry" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "document_entry_type" varchar NOT NULL, "document_entry_id" uuid NOT NULL, "audit_session_id" uuid NOT NULL, "audit_process_task_management_id" uuid NOT NULL, "audit_improve_reason" varchar, "audit_execution_description" varchar, "audit_proof_material" varchar, "audit_improve_schedule_date" timestamptz, "self_evaluation" integer, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "id_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("audit_process_task_management_id") REFERENCES "public"."audit_process_task_management"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."audit_process_management_improvement_entry" IS E'管考改善項目紀錄';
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
CREATE TRIGGER "set_public_audit_process_management_improvement_entry_updated_at"
BEFORE UPDATE ON "public"."audit_process_management_improvement_entry"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_process_management_improvement_entry_updated_at" ON "public"."audit_process_management_improvement_entry"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
