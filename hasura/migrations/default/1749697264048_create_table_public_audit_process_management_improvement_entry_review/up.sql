CREATE TABLE "public"."audit_process_management_improvement_entry_review" ("id" uuid NOT NULL, "public_audit_process_management_improvement_entry_id" uuid NOT NULL, "reviewer_type" varchar NOT NULL, "review_status" boolean, "review_note" varchar, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("public_audit_process_management_improvement_entry_id") REFERENCES "public"."audit_process_management_improvement_entry"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."audit_process_management_improvement_entry_review" IS E'主管/上級/中央機關審核';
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
CREATE TRIGGER "set_public_audit_process_management_improvement_entry_review_updated_at"
BEFORE UPDATE ON "public"."audit_process_management_improvement_entry_review"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_process_management_improvement_entry_review_updated_at" ON "public"."audit_process_management_improvement_entry_review"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
