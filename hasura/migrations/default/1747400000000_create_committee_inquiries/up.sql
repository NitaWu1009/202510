CREATE TABLE "public"."committee_inquiries" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "pre_committee_id" uuid NOT NULL,
    "is_replied" boolean NOT NULL DEFAULT false,
    "year" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "updated_by" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("pre_committee_id") REFERENCES "public"."committee"("id") ON UPDATE restrict ON DELETE restrict
);

-- Create trigger for updated_at
CREATE TRIGGER "set_public_committee_inquiries_updated_at"
BEFORE UPDATE ON "public"."committee_inquiries"
FOR EACH ROW
EXECUTE FUNCTION "public"."set_current_timestamp_updated_at"();

-- Add comments
COMMENT ON TABLE public.committee_inquiries IS '推薦稽核委員';
COMMENT ON COLUMN public.committee_inquiries.id IS '編號';
COMMENT ON COLUMN public.committee_inquiries.pre_committee_id IS '推薦人';
COMMENT ON COLUMN public.committee_inquiries.is_replied IS '是否已回覆';
COMMENT ON COLUMN public.committee_inquiries.year IS '年度';
COMMENT ON COLUMN public.committee_inquiries.created_at IS '建立時間';
COMMENT ON COLUMN public.committee_inquiries.updated_at IS '更新時間';
COMMENT ON COLUMN public.committee_inquiries.updated_by IS '更新者';