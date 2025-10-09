CREATE TABLE "public"."technical_inspection_item_score" ("id" uuid NOT NULL, "audit_session_id" uuid NOT NULL, "technical_inspection_item_id" uuid NOT NULL, "score" integer, "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "deleted_at" timestamptz, "is_deleted" boolean NOT NULL DEFAULT False, PRIMARY KEY ("id") , FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict, FOREIGN KEY ("technical_inspection_item_id") REFERENCES "public"."technical_inspection_item"("id") ON UPDATE restrict ON DELETE restrict, UNIQUE ("id"));COMMENT ON TABLE "public"."technical_inspection_item_score" IS E'技術檢測項目評分表';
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
CREATE TRIGGER "set_public_technical_inspection_item_score_updated_at"
BEFORE UPDATE ON "public"."technical_inspection_item_score"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_technical_inspection_item_score_updated_at" ON "public"."technical_inspection_item_score"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
