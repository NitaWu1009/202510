-- Create committee table
CREATE TABLE public.committee (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    authority_id UUID NOT NULL REFERENCES public.authorities(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    name TEXT NOT NULL,
    job_title TEXT NOT NULL,
    mobile_number varchar(20) NOT NULL,
    phone_number varchar(20),
    email varchar(255) NOT NULL,
    dimension_id UUID REFERENCES public.phrases(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    committee_type_id UUID REFERENCES public.phrases(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    addr_city TEXT,
    addr_dict TEXT,
    addr_road TEXT,
    origin_addr_city TEXT,
    origin_addr_dict TEXT,
    origin_addr_road TEXT,
    skill TEXT,
    special_feedback TEXT,
    plate TEXT,
    diet_type_id UUID REFERENCES public.phrases(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    clothes_size_id UUID REFERENCES public.clothes_size(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    is_leader BOOLEAN DEFAULT FALSE,
    bank_account TEXT,
    comments TEXT,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at timestamptz
);

COMMENT ON TABLE "public"."committee" IS E'稽核委員';

-- Create trigger for updated_at
CREATE TRIGGER set_public_committee_updated_at
BEFORE UPDATE ON public.committee
FOR EACH ROW
EXECUTE FUNCTION public.set_current_timestamp_updated_at();

COMMENT ON TRIGGER set_public_committee_updated_at ON public.committee
IS 'trigger to set value of column "updated_at" to current timestamp on row update';


-- Insert committee_type phrases
INSERT INTO public.phrases (code, name, "order", updated_by, created_at, updated_at) VALUES
    ('committee_type', '政府機關', '1', 'system', '2025-05-10T15:00:00+00:00', '2025-05-10T15:00:00+00:00'),
    ('committee_type', '學研機構', '2', 'system', '2025-05-10T15:00:00+00:00', '2025-05-10T15:00:00+00:00'),
    ('committee_type', '業界專家', '3', 'system', '2025-05-10T15:00:00+00:00', '2025-05-10T15:00:00+00:00'),
    ('committee_type', '當然委員', '4', 'system', '2025-05-10T15:00:00+00:00', '2025-05-10T15:00:00+00:00');