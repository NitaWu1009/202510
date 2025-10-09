-- Create next_committee_attachment table
CREATE TABLE IF NOT EXISTS public.next_committee_attachment (
    id uuid DEFAULT public.gen_random_uuid() NOT NULL PRIMARY KEY,
    next_committee_id uuid NOT NULL,
    type text NOT NULL,
    audit_year integer NOT NULL,
    fname text NOT NULL,
    fpath text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

-- Add foreign key constraint to next_committees table
ALTER TABLE ONLY public.next_committee_attachment
    ADD CONSTRAINT next_committee_attachment_next_committee_id_fkey 
    FOREIGN KEY (next_committee_id) REFERENCES public.next_committees(id) 
    ON UPDATE CASCADE ON DELETE CASCADE;

-- Add update trigger for updated_at
CREATE TRIGGER set_public_next_committee_attachment_updated_at
    BEFORE UPDATE ON public.next_committee_attachment
    FOR EACH ROW
    EXECUTE FUNCTION public.set_current_timestamp_updated_at();

-- Add indexes for common queries
CREATE INDEX next_committee_attachment_next_committee_id_idx 
    ON public.next_committee_attachment (next_committee_id);

CREATE INDEX next_committee_attachment_type_year_idx 
    ON public.next_committee_attachment (type, audit_year);