-- Create next_committee_session_inquiries table
CREATE TABLE "public"."next_committee_session_inquiries" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "next_committee_id" uuid NOT NULL,
    "audit_session_id" uuid NOT NULL,
    "is_replied" boolean NOT NULL DEFAULT false,
    "year" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "updated_by" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("next_committee_id") REFERENCES "public"."next_committees"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict
);

-- Create next_observer_session_inquiries table
CREATE TABLE "public"."next_observer_session_inquiries" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "next_observer_id" uuid NOT NULL,
    "audit_session_id" uuid NOT NULL,
    "is_replied" boolean NOT NULL DEFAULT false,
    "year" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "updated_by" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("next_observer_id") REFERENCES "public"."next_observers"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("audit_session_id") REFERENCES "public"."audit_sessions"("id") ON UPDATE restrict ON DELETE restrict
);

-- Add next_observer_id field to inquiry_access_code table
ALTER TABLE "public"."inquiry_access_code" ADD COLUMN "next_observer_id" uuid NULL;

-- Add foreign key constraint to next_observers table
ALTER TABLE "public"."inquiry_access_code"
  ADD CONSTRAINT "inquiry_access_code_next_observer_id_fkey"
  FOREIGN KEY ("next_observer_id")
  REFERENCES "public"."next_observers" ("id")
  ON UPDATE CASCADE
  ON DELETE SET NULL;

-- Create triggers for updated_at
CREATE TRIGGER "set_public_next_committee_session_inquiries_updated_at"
BEFORE UPDATE ON "public"."next_committee_session_inquiries"
FOR EACH ROW
EXECUTE FUNCTION "public"."set_current_timestamp_updated_at"();

CREATE TRIGGER "set_public_next_observer_session_inquiries_updated_at"
BEFORE UPDATE ON "public"."next_observer_session_inquiries"
FOR EACH ROW
EXECUTE FUNCTION "public"."set_current_timestamp_updated_at"();
