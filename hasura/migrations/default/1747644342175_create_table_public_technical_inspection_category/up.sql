CREATE TABLE "public"."technical_inspection_category" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "type_id" uuid NOT NULL,
    "name" varchar NOT NULL,
    "allocation" varchar,
    "order" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT FALSE,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("type_id") REFERENCES "public"."audit_document_mgmt" ("id") ON UPDATE restrict ON DELETE restrict
);
COMMENT ON TABLE "public"."technical_inspection_category" IS E'技術檢測填報項目大項';
COMMENT ON COLUMN "public"."technical_inspection_category"."type_id" IS '稽核文件類型 ID';
COMMENT ON COLUMN "public"."technical_inspection_category"."name" IS E'分類名稱';
COMMENT ON COLUMN "public"."technical_inspection_category"."allocation" IS E'配分';
COMMENT ON COLUMN "public"."technical_inspection_category"."order" IS E'順序';
COMMENT ON COLUMN "public"."technical_inspection_category"."created_at" IS '建立時間';
COMMENT ON COLUMN "public"."technical_inspection_category"."updated_at" IS '更新時間';
COMMENT ON COLUMN "public"."technical_inspection_category"."deleted_at" IS '刪除時間';
COMMENT ON COLUMN "public"."technical_inspection_category"."is_deleted" IS '是否已刪除';
CREATE EXTENSION IF NOT EXISTS pgcrypto;