CREATE TABLE "public"."data_search" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now(), "source_id" uuid NOT NULL, "authorities_1_id" uuid NOT NULL, "authorities_2_id" uuid NOT NULL, "authorities_3_id" uuid NOT NULL, "agency_id" uuid NOT NULL, "level_id" uuid NOT NULL, "data_date" date NOT NULL, "fpath" text NOT NULL, "fname" varchar NOT NULL, "search_count" integer NOT NULL, "is_active" boolean NOT NULL DEFAULT true, "updated_by" varchar NOT NULL, PRIMARY KEY ("id") , FOREIGN KEY ("source_id") REFERENCES "public"."phrases"("id") ON UPDATE no action ON DELETE no action, FOREIGN KEY ("authorities_1_id") REFERENCES "public"."authorities"("id") ON UPDATE no action ON DELETE no action, FOREIGN KEY ("authorities_2_id") REFERENCES "public"."authorities"("id") ON UPDATE no action ON DELETE no action, FOREIGN KEY ("authorities_3_id") REFERENCES "public"."authorities"("id") ON UPDATE no action ON DELETE no action, FOREIGN KEY ("agency_id") REFERENCES "public"."phrases"("id") ON UPDATE no action ON DELETE no action, FOREIGN KEY ("level_id") REFERENCES "public"."phrases"("id") ON UPDATE no action ON DELETE no action);COMMENT ON TABLE "public"."data_search" IS E'資料檢索';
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
CREATE TRIGGER "set_public_data_search_updated_at"
BEFORE UPDATE ON "public"."data_search"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_data_search_updated_at" ON "public"."data_search"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
