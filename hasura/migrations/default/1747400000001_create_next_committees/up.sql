CREATE TABLE "public"."next_committees" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "authority_id" uuid NOT NULL,
    "job_title" text NOT NULL,
    "phone_number" varchar(20),
    "name" varchar(255) NOT NULL,
    "email" text NOT NULL,
    "expertise" text,
    "comment" text,
    "special_feedback" text,
    "is_selected" boolean NOT NULL DEFAULT false,
    "dimension_id" uuid,
    "committee_type_id" uuid NULL,
    "is_ai_recommend" boolean NOT NULL DEFAULT false,
    "is_agree" boolean NOT NULL DEFAULT false,
    "committee_inquiry_id" uuid NULL,
    "recommended_committee_id" uuid NULL,
    "committee_id" uuid NULL,
    "diet_type_id" UUID REFERENCES public.phrases(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    "plate" TEXT,
    "bank_account" TEXT,
    "year" integer NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "updated_by" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("dimension_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("committee_type_id") REFERENCES "public"."phrases"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("recommended_committee_id") REFERENCES "public"."committee"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("committee_id") REFERENCES "public"."committee"("id") ON UPDATE restrict ON DELETE restrict,
    FOREIGN KEY ("committee_inquiry_id") REFERENCES "public"."committee_inquiries"("id") ON UPDATE restrict ON DELETE restrict
);

-- Create trigger for updated_at
CREATE TRIGGER "set_public_next_committees_updated_at"
BEFORE UPDATE ON "public"."next_committees"
FOR EACH ROW
EXECUTE FUNCTION "public"."set_current_timestamp_updated_at"();

-- Add comments
COMMENT ON TABLE public.next_committees IS '下屆稽核委員';
COMMENT ON COLUMN public.next_committees.id IS '編號';
COMMENT ON COLUMN public.next_committees.authority_id IS '機關ID';
COMMENT ON COLUMN public.next_committees.job_title IS '職稱';
COMMENT ON COLUMN public.next_committees.name IS '名稱';
COMMENT ON COLUMN public.next_committees.phone_number IS '電話';
COMMENT ON COLUMN public.next_committees.email IS '電子郵件';
COMMENT ON COLUMN public.next_committees.expertise IS '專長領域';
COMMENT ON COLUMN public.next_committees.comment IS '備註';
COMMENT ON COLUMN public.next_committees.special_feedback IS '稽核特別表現';
COMMENT ON COLUMN public.next_committees.is_selected IS '是否入選';
COMMENT ON COLUMN public.next_committees.dimension_id IS '構面ID';
COMMENT ON COLUMN public.next_committees.committee_type_id IS '分類ID';
COMMENT ON COLUMN public.next_committees.is_ai_recommend IS '是否AI推薦';
COMMENT ON COLUMN public.next_committees.is_agree IS '是否同意';
COMMENT ON COLUMN public.next_committees.committee_inquiry_id IS '稽核委員意願信ID';
COMMENT ON COLUMN public.next_committees.recommended_committee_id IS '推薦稽核委員ID';
COMMENT ON COLUMN public.next_committees.committee_id IS '稽核委員資料庫ID';
COMMENT ON COLUMN public.next_committees.diet_type_id IS '飲食';
COMMENT ON COLUMN public.next_committees.plate IS '車牌';
COMMENT ON COLUMN public.next_committees.bank_account IS '銀行/郵局帳戶';
COMMENT ON COLUMN public.next_committees.year IS '年度';
COMMENT ON COLUMN public.next_committees.created_at IS '建立時間';
COMMENT ON COLUMN public.next_committees.updated_at IS '更新時間';
COMMENT ON COLUMN public.next_committees.updated_by IS '更新者';