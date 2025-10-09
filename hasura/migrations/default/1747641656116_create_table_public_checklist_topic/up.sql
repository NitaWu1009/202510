CREATE TABLE "public"."checklist_topic" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "checklist_id" uuid NOT NULL,
    "title" varchar NOT NULL,
    "aspect" varchar NOT NULL,
    "order" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT FALSE,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("checklist_id") REFERENCES "public"."checklist"("id") ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT checklist_topic_aspect_check CHECK (
        "aspect" IN ('strategy', 'management', 'technology')
    )
);
COMMENT ON TABLE "public"."checklist_topic" IS E'查檢表大項';
COMMENT ON COLUMN "public"."checklist_topic"."checklist_id" IS E'查檢表 ID';
COMMENT ON COLUMN "public"."checklist_topic"."title" IS E'大項標題';
COMMENT ON COLUMN "public"."checklist_topic"."aspect" IS E'構面';
COMMENT ON COLUMN "public"."checklist_topic"."order" IS E'順序';
COMMENT ON COLUMN "public"."checklist_topic"."deleted_at" IS E'刪除時間';
COMMENT ON COLUMN "public"."checklist_topic"."is_deleted" IS E'是否已刪除';
CREATE EXTENSION IF NOT EXISTS pgcrypto;