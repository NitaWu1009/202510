-- Create audit_session_attachment table
CREATE TABLE IF NOT EXISTS public.audit_session_attachment (
    id uuid DEFAULT public.gen_random_uuid() NOT NULL PRIMARY KEY,
    audit_sessions_id uuid NOT NULL,
    session_attachment_type_id uuid NOT NULL,
    fname text NOT NULL,
    fpath text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

-- Add foreign key constraints
ALTER TABLE ONLY public.audit_session_attachment
    ADD CONSTRAINT audit_session_attachment_audit_sessions_id_fkey 
    FOREIGN KEY (audit_sessions_id) REFERENCES public.audit_sessions(id) 
    ON UPDATE CASCADE ON DELETE CASCADE;

ALTER TABLE ONLY public.audit_session_attachment
    ADD CONSTRAINT audit_session_attachment_session_attachment_type_id_fkey
    FOREIGN KEY (session_attachment_type_id) REFERENCES public.session_attachment_type(id)
    ON UPDATE CASCADE ON DELETE RESTRICT;

-- Add update trigger for updated_at
CREATE TRIGGER set_public_audit_session_attachment_updated_at
    BEFORE UPDATE ON public.audit_session_attachment
    FOR EACH ROW
    EXECUTE FUNCTION public.set_current_timestamp_updated_at();

-- Add indexes for common queries
CREATE INDEX audit_session_attachment_audit_sessions_id_idx 
    ON public.audit_session_attachment (audit_sessions_id);

CREATE INDEX audit_session_attachment_type_idx 
    ON public.audit_session_attachment (session_attachment_type_id);