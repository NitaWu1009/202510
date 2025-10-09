CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE "public"."checklist" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "name" varchar NOT NULL,
    "category" varchar NOT NULL,
    "type_id" uuid NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT false,
    PRIMARY KEY ("id"),
    CONSTRAINT checklist_category_check CHECK (category IN ('gov', 'non_gov', 'ind_control')),
    CONSTRAINT checklist_type_id_fkey FOREIGN KEY ("type_id") REFERENCES "public"."audit_document_mgmt" ("id") ON UPDATE RESTRICT ON DELETE RESTRICT
);
COMMENT ON TABLE "public"."checklist" IS E'查檢表';
COMMENT ON COLUMN "public"."checklist"."name" IS '名稱';
COMMENT ON COLUMN "public"."checklist"."category" IS '類型: (gov: 公務機關, non_gov: 特定非公務機關, ind_control: 工控)';
COMMENT ON COLUMN "public"."checklist"."type_id" IS '稽核文件類型 ID';
COMMENT ON COLUMN "public"."checklist"."created_at" IS '建立時間';
COMMENT ON COLUMN "public"."checklist"."updated_at" IS '更新時間';
COMMENT ON COLUMN "public"."checklist"."deleted_at" IS '刪除時間';
COMMENT ON COLUMN "public"."checklist"."is_deleted" IS '是否已刪除';
CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"() RETURNS TRIGGER AS $$
DECLARE _new record;
BEGIN _new := NEW;
_new."updated_at" = NOW();
RETURN _new;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER "set_public_checklist_updated_at" BEFORE
UPDATE ON "public"."checklist" FOR EACH ROW EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_checklist_updated_at" ON "public"."checklist" IS 'trigger to set value of column "updated_at" to current timestamp on row update';