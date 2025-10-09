CREATE TABLE "public"."audit_email" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "type_id" uuid NOT NULL,
    "topic" varchar NOT NULL,
    "content" text NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT false,
    PRIMARY KEY ("id"),
    CONSTRAINT "fk_audit_email_type_id" FOREIGN KEY ("type_id") REFERENCES "public"."audit_document_mgmt"("id")
);
COMMENT ON TABLE "public"."audit_email" IS E'稽核相關 EMAIL 說明內容';
COMMENT ON COLUMN "public"."audit_email"."type_id" IS E'類型ID';
COMMENT ON COLUMN "public"."audit_email"."topic" IS E'主旨';
COMMENT ON COLUMN "public"."audit_email"."content" IS E'內文';
COMMENT ON COLUMN "public"."audit_email"."created_at" IS E'建立時間';
COMMENT ON COLUMN "public"."audit_email"."updated_at" IS E'更新時間';
COMMENT ON COLUMN "public"."audit_email"."deleted_at" IS E'刪除時間';
COMMENT ON COLUMN "public"."audit_email"."is_deleted" IS E'是否已刪除';
CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"() RETURNS TRIGGER AS $$
DECLARE _new record;
BEGIN _new := NEW;
_new."updated_at" = NOW();
RETURN _new;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER "set_public_audit_email_updated_at" BEFORE
UPDATE ON "public"."audit_email" FOR EACH ROW EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_email_updated_at" ON "public"."audit_email" IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;