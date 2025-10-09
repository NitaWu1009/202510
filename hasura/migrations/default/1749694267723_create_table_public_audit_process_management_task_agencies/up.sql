CREATE TABLE "public"."audit_process_management_task_agencies" ("id" uuid NOT NULL, "audit_process_management_task_id" uuid NOT NULL, "authority_id" uuid NOT NULL, "name" varchar NOT NULL, "email" bpchar NOT NULL, "type" varchar NOT NULL, "concat_id" uuid, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamptz, PRIMARY KEY ("id") , FOREIGN KEY ("audit_process_management_task_id") REFERENCES "public"."audit_process_management_task"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."audit_process_management_task_agencies" IS E'管考作業-機關聯絡人';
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
CREATE TRIGGER "set_public_audit_process_management_task_agencies_updated_at"
BEFORE UPDATE ON "public"."audit_process_management_task_agencies"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_process_management_task_agencies_updated_at" ON "public"."audit_process_management_task_agencies"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
