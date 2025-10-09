CREATE TABLE "public"."recommender_inquiries" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "pre_observer_id" uuid,
    "is_replied" boolean NOT NULL DEFAULT false,
    "year" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "updated_by" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("pre_observer_id") REFERENCES "public"."observer"("id") ON UPDATE restrict ON DELETE restrict
);

CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"()
RETURNS TRIGGER AS $$
BEGIN
  NEW."updated_at" = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER "set_public_recommender_inquiries_updated_at"
BEFORE UPDATE ON "public"."recommender_inquiries"
FOR EACH ROW
EXECUTE FUNCTION "public"."set_current_timestamp_updated_at"();