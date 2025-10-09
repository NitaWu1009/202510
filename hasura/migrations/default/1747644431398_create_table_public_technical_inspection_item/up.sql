CREATE TABLE "public"."technical_inspection_item" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "category_id" uuid NOT NULL,
    "name" varchar NOT NULL,
    "order" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT FALSE,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("category_id") REFERENCES "public"."technical_inspection_category"("id") ON UPDATE restrict ON DELETE restrict
);
COMMENT ON TABLE "public"."technical_inspection_item" IS E'技術檢測填報項目小項';
COMMENT ON COLUMN "public"."technical_inspection_item"."category_id" IS E'所屬分類 ID';
COMMENT ON COLUMN "public"."technical_inspection_item"."name" IS E'項目名稱';
COMMENT ON COLUMN "public"."technical_inspection_item"."order" IS E'順序';
COMMENT ON COLUMN "public"."technical_inspection_item"."created_at" IS '建立時間';
COMMENT ON COLUMN "public"."technical_inspection_item"."updated_at" IS '更新時間';
COMMENT ON COLUMN "public"."technical_inspection_item"."deleted_at" IS '刪除時間';
COMMENT ON COLUMN "public"."technical_inspection_item"."is_deleted" IS '是否已刪除';
CREATE EXTENSION IF NOT EXISTS pgcrypto;