CREATE TABLE "public"."observer_session_score_weight" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "type_id" uuid NOT NULL,
    "subjective_weight" integer NOT NULL,
    "objective_weight" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT false,
    PRIMARY KEY ("id"),
    CONSTRAINT "subjective_weight_range" CHECK (
        subjective_weight >= 1
        AND subjective_weight <= 100
    ),
    CONSTRAINT "objective_weight_range" CHECK (
        objective_weight >= 1
        AND objective_weight <= 100
    ),
    CONSTRAINT "observer_session_score_weight_type_id_fkey" FOREIGN KEY ("type_id") REFERENCES "public"."audit_document_mgmt" ("id") ON UPDATE restrict ON DELETE restrict
);
COMMENT ON TABLE "public"."observer_session_score_weight" IS E'觀察員場次評分比重設定';
COMMENT ON COLUMN "public"."observer_session_score_weight"."type_id" IS E'稽核文件類型 ID';
COMMENT ON COLUMN "public"."observer_session_score_weight"."subjective_weight" IS E'主觀分數 (1-100)';
COMMENT ON COLUMN "public"."observer_session_score_weight"."objective_weight" IS E'客觀分數 (1-100)';
COMMENT ON COLUMN "public"."observer_session_score_weight"."created_at" IS E'建立時間';
COMMENT ON COLUMN "public"."observer_session_score_weight"."updated_at" IS E'更新時間';
COMMENT ON COLUMN "public"."observer_session_score_weight"."deleted_at" IS E'刪除時間';
COMMENT ON COLUMN "public"."observer_session_score_weight"."is_deleted" IS E'是否已刪除';
CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"() RETURNS TRIGGER AS $$
DECLARE _new record;
BEGIN _new := NEW;
_new."updated_at" = NOW();
RETURN _new;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER "set_public_observer_session_score_weight_updated_at" BEFORE
UPDATE ON "public"."observer_session_score_weight" FOR EACH ROW EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_observer_session_score_weight_updated_at" ON "public"."observer_session_score_weight" IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;