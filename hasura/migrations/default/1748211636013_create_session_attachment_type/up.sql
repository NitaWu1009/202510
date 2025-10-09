-- Create session_attachment_type table
CREATE TABLE IF NOT EXISTS public.session_attachment_type (
    id uuid DEFAULT public.gen_random_uuid() NOT NULL PRIMARY KEY,
    name varchar NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

-- Add update trigger for updated_at
CREATE TRIGGER set_public_session_attachment_type_updated_at
    BEFORE UPDATE ON public.session_attachment_type
    FOR EACH ROW
    EXECUTE FUNCTION public.set_current_timestamp_updated_at();

-- Insert default session attachment types
INSERT INTO public.session_attachment_type (name) VALUES 
    ('稽核時程'),
    ('技術檢測報告'),
    ('資安治理成熟度評估結果');