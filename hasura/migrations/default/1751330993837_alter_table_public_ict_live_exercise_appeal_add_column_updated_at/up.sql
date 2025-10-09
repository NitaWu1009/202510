alter table "public"."ict_live_exercise_appeal" add column "updated_at" timestamptz
 null default now();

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
CREATE TRIGGER "set_public_ict_live_exercise_appeal_updated_at"
BEFORE UPDATE ON "public"."ict_live_exercise_appeal"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_ict_live_exercise_appeal_updated_at" ON "public"."ict_live_exercise_appeal"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
