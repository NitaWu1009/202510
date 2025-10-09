CREATE TABLE "public"."next_observers" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "authority_id" uuid NOT NULL,
    "job_title" text NOT NULL,
    "is_security_person" boolean NOT NULL DEFAULT false,
    "security_category" text NOT NULL,
    "years_of_security_experience" integer NOT NULL DEFAULT 0,
    "years_of_security_audit" integer NOT NULL DEFAULT 0,
    "certificates" text NOT NULL,
    "is_selected" boolean NOT NULL DEFAULT false,
    "dimension_id" uuid NOT NULL,
    "is_ai_recommend" boolean NOT NULL DEFAULT false,
    "is_agree" boolean NOT NULL DEFAULT false,
    "recommended_inquiry_id" uuid NOT NULL,
    "recommended_observer_id" uuid NOT NULL,
    "observer_id" uuid NULL,
    "year" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "updated_by" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("dimension_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("recommended_observer_id") REFERENCES "public"."observer"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("observer_id") REFERENCES "public"."observer"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("recommended_inquiry_id") REFERENCES "public"."recommender_inquiries"("id") ON UPDATE restrict ON DELETE restrict
);

CREATE TRIGGER "set_public_next_observers_updated_at"
BEFORE UPDATE ON "public"."next_observers"
FOR EACH ROW
EXECUTE FUNCTION "public"."set_current_timestamp_updated_at"();