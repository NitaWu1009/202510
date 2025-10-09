CREATE TABLE "public"."audit_session_mails" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "audit_session_id" uuid NOT NULL, "topic" varchar, "content" text, "over_date" date NOT NULL DEFAULT now(), "created_at" timestamp NOT NULL DEFAULT now(), "updated_at" timestamp NOT NULL DEFAULT now(), "is_deleted" boolean NOT NULL DEFAULT False, "deleted_at" timestamp, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE no action ON DELETE restrict, UNIQUE ("id"), UNIQUE ("audit_session_id"));COMMENT ON TABLE "public"."audit_session_mails" IS E'受稽機關通知信';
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
CREATE TRIGGER "set_public_audit_session_mails_updated_at"
BEFORE UPDATE ON "public"."audit_session_mails"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_session_mails_updated_at" ON "public"."audit_session_mails"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
