-- Recreate committee_attachment table
CREATE TABLE "public"."committee_attachment" (
  "id" uuid NOT NULL DEFAULT gen_random_uuid(), 
  "committee_id" uuid NOT NULL, 
  "type" text NOT NULL, 
  "audit_year" integer,
  "fname" text NOT NULL, 
  "fpath" text NOT NULL, 
  "created_at" timestamptz NOT NULL DEFAULT now(), 
  "updated_at" timestamptz NOT NULL DEFAULT now(), 
  PRIMARY KEY ("id"),
  FOREIGN KEY ("committee_id") REFERENCES "public"."committee"("id") ON UPDATE restrict ON DELETE restrict
);

-- Recreate trigger for updated_at
CREATE TRIGGER "set_public_committee_attachment_updated_at"
BEFORE UPDATE ON "public"."committee_attachment"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();