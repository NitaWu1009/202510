CREATE TABLE "public"."audit_sessions" (
  "id" uuid NOT NULL DEFAULT gen_random_uuid(),
  "created_at" timestamptz NOT NULL DEFAULT now(),
  "updated_at" timestamptz NOT NULL DEFAULT now(),
  "authority_id" uuid NOT NULL,
  "on_site_audit_date" date,
  "ci_audit_date" date,
  "tech_audit_start_date" date,
  "tech_audit_end_date" date,
  "is_industry_control" boolean NOT NULL DEFAULT false,
  "is_tech_inspection" boolean NOT NULL DEFAULT false,
  "ci_domain_id" uuid,
  "audit_category_id" uuid,
  "audit_method_id" uuid,
  "audit_group_id" uuid,
  "comments" text,
  "budget" numeric(15,2),
  "status" text NOT NULL DEFAULT 'draft',
  "updated_by" text NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict,
  FOREIGN KEY ("ci_domain_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict,
  FOREIGN KEY ("audit_category_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict,
  FOREIGN KEY ("audit_method_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict,
  FOREIGN KEY ("audit_group_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict
);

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

CREATE TRIGGER "set_public_audit_sessions_updated_at"
BEFORE UPDATE ON "public"."audit_sessions"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();

COMMENT ON TRIGGER "set_public_audit_sessions_updated_at" ON "public"."audit_sessions" 
IS 'trigger to set value of column "updated_at" to current timestamp on row update';

-- Add appropriate indexes
CREATE INDEX "audit_sessions_authority_id_idx" ON "public"."audit_sessions" ("authority_id");
CREATE INDEX "audit_sessions_audit_category_id_idx" ON "public"."audit_sessions" ("audit_category_id");
CREATE INDEX "audit_sessions_status_idx" ON "public"."audit_sessions" ("status");
CREATE INDEX "audit_sessions_on_site_audit_date_idx" ON "public"."audit_sessions" ("on_site_audit_date");