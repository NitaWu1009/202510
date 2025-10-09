CREATE TABLE public.inquiry_access_code (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    observer_id UUID REFERENCES public.observer(id),
    code VARCHAR(64) NOT NULL UNIQUE,
    expired_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- Create update_at trigger if not already exists
CREATE TRIGGER set_inquiry_access_code_updated_at
BEFORE UPDATE ON public.inquiry_access_code
FOR EACH ROW
EXECUTE FUNCTION public.set_current_timestamp_updated_at();

-- Create index on code for faster lookups
CREATE INDEX idx_inquiry_access_code_code ON public.inquiry_access_code(code);