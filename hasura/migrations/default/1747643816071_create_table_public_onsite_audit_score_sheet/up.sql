CREATE TABLE "public"."onsite_audit_score_sheet" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "type_id" uuid NOT NULL,
    "note" text,
    "name" varchar NOT NULL,
    "category" varchar NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" Timestamp NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT FALSE,
    PRIMARY KEY ("id"),
    CONSTRAINT onsite_audit_score_sheet_category_check CHECK (category IN ('strat_mgmt_tech', 'ind_control')),
    CONSTRAINT onsite_audit_score_sheet_type_id_fkey FOREIGN KEY ("type_id") REFERENCES "public"."audit_document_mgmt" ("id") ON UPDATE restrict ON DELETE restrict
);
COMMENT ON TABLE "public"."onsite_audit_score_sheet" IS E'實地稽核評分表';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."type_id" IS '稽核文件類型 ID';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."note" IS '備註';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."name" IS '文件名稱';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."category" IS '類型: (strat_mgmt_tech: 策略管理技術, ind_control: 工控)';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."created_at" IS '建立時間';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."updated_at" IS '更新時間';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."deleted_at" IS '刪除時間';
COMMENT ON COLUMN "public"."onsite_audit_score_sheet"."is_deleted" IS '是否已刪除';
CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"() RETURNS TRIGGER AS $$
DECLARE _new record;
BEGIN _new := NEW;
_new."updated_at" = NOW();
RETURN _new;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER "set_public_onsite_audit_score_sheet_updated_at" BEFORE
UPDATE ON "public"."onsite_audit_score_sheet" FOR EACH ROW EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_onsite_audit_score_sheet_updated_at" ON "public"."onsite_audit_score_sheet" IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;