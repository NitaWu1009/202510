CREATE TABLE "public"."onsite_audit_score_item" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "sheet_id" uuid NOT NULL,
    "aspect" varchar NOT NULL,
    "content" text,
    "max_score" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT FALSE,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("sheet_id") REFERENCES "public"."onsite_audit_score_sheet"("id") ON UPDATE restrict ON DELETE restrict,
    CONSTRAINT onsite_audit_score_item_aspect_check CHECK (
        "aspect" IN ('strategy', 'management', 'technology')
    )
);
COMMENT ON TABLE "public"."onsite_audit_score_item" IS E'實地稽核評分表小項';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
COMMENT ON COLUMN "public"."onsite_audit_score_item"."aspect" IS '構面 (strategy: 策略面, management: 管理面, technology: 技術面)';
COMMENT ON COLUMN "public"."onsite_audit_score_item"."content" IS '稽核項目';
COMMENT ON COLUMN "public"."onsite_audit_score_item"."max_score" IS '最高分';
COMMENT ON COLUMN "public"."onsite_audit_score_item"."created_at" IS '建立時間';
COMMENT ON COLUMN "public"."onsite_audit_score_item"."updated_at" IS '更新時間';
COMMENT ON COLUMN "public"."onsite_audit_score_item"."deleted_at" IS '刪除時間';
COMMENT ON COLUMN "public"."onsite_audit_score_item"."is_deleted" IS '是否已刪除';