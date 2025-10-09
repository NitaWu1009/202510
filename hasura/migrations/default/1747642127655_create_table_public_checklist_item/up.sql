CREATE TABLE "public"."checklist_item" (
    "id" uuid NOT NULL,
    "topic_id" uuid NOT NULL,
    "content" text NOT NULL,
    "audit_focus" text,
    "audit_basis" text,
    "audit_reference" text,
    "audit_evidence" text,
    "audit_code" varchar,
    "order" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT FALSE,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("topic_id") REFERENCES "public"."checklist_topic"("id") ON UPDATE restrict ON DELETE restrict
);
COMMENT ON TABLE "public"."checklist_item" IS E'查檢表小項';
COMMENT ON COLUMN "public"."checklist_item"."topic_id" IS E'查檢表大項 ID';
COMMENT ON COLUMN "public"."checklist_item"."content" IS E'內文';
COMMENT ON COLUMN "public"."checklist_item"."audit_focus" IS E'稽核重點';
COMMENT ON COLUMN "public"."checklist_item"."audit_basis" IS E'稽核依據';
COMMENT ON COLUMN "public"."checklist_item"."audit_reference" IS E'稽核參考基準';
COMMENT ON COLUMN "public"."checklist_item"."audit_evidence" IS E'稽核佐證資料';
COMMENT ON COLUMN "public"."checklist_item"."audit_code" IS E'稽核代碼';
COMMENT ON COLUMN "public"."checklist_item"."order" IS E'順序';
COMMENT ON COLUMN "public"."checklist_item"."created_at" IS E'建立時間';
COMMENT ON COLUMN "public"."checklist_item"."updated_at" IS E'更新時間';
COMMENT ON COLUMN "public"."checklist_item"."deleted_at" IS E'刪除時間';
COMMENT ON COLUMN "public"."checklist_item"."is_deleted" IS E'是否已刪除';