-- Create audit_session_next_observers table
CREATE TABLE IF NOT EXISTS public.audit_session_next_observers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_session_id UUID NOT NULL REFERENCES public.audit_sessions(id) ON DELETE CASCADE,
    next_observers_id UUID NOT NULL REFERENCES public.next_observers(id) ON DELETE CASCADE,
    is_attend BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT FALSE,
    UNIQUE(audit_session_id, next_observers_id)
);

-- Create audit_session_next_committees table
CREATE TABLE IF NOT EXISTS public.audit_session_next_committees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_session_id UUID NOT NULL REFERENCES public.audit_sessions(id) ON DELETE CASCADE,
    next_committees_id UUID NOT NULL REFERENCES public.next_committees(id) ON DELETE CASCADE,
    is_attend BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT FALSE,
    UNIQUE(audit_session_id, next_committees_id)
);

-- Create audit_session_auditors table
CREATE TABLE IF NOT EXISTS public.audit_session_auditors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_session_id UUID NOT NULL REFERENCES public.audit_sessions(id) ON DELETE CASCADE,
    auditor_id UUID NOT NULL REFERENCES public.auditor(id) ON DELETE CASCADE,
    is_attend BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT FALSE,
    UNIQUE(audit_session_id, auditor_id)
);

-- Create audit_session_other_workers table
CREATE TABLE IF NOT EXISTS public.audit_session_other_workers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_session_id UUID NOT NULL REFERENCES public.audit_sessions(id) ON DELETE CASCADE,
    authorities_id UUID REFERENCES public.authorities(id),
    name VARCHAR NOT NULL DEFAULT '',
    email VARCHAR NOT NULL DEFAULT '',
    committee_type_id UUID REFERENCES public.phrases(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT FALSE
);

-- Create audit_session_agencies table
CREATE TABLE IF NOT EXISTS public.audit_session_agencies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_session_id UUID NOT NULL REFERENCES public.audit_sessions(id) ON DELETE CASCADE,
    name VARCHAR NOT NULL,
    phone_number VARCHAR NOT NULL,
    email VARCHAR NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT FALSE
);

-- Add triggers for updating the updated_at timestamp
CREATE OR REPLACE FUNCTION update_timestamp_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_audit_session_next_observers_timestamp BEFORE UPDATE ON public.audit_session_next_observers FOR EACH ROW EXECUTE PROCEDURE update_timestamp_column();
CREATE TRIGGER update_audit_session_next_committees_timestamp BEFORE UPDATE ON public.audit_session_next_committees FOR EACH ROW EXECUTE PROCEDURE update_timestamp_column();
CREATE TRIGGER update_audit_session_auditors_timestamp BEFORE UPDATE ON public.audit_session_auditors FOR EACH ROW EXECUTE PROCEDURE update_timestamp_column();
CREATE TRIGGER update_audit_session_other_workers_timestamp BEFORE UPDATE ON public.audit_session_other_workers FOR EACH ROW EXECUTE PROCEDURE update_timestamp_column();
CREATE TRIGGER update_audit_session_agencies_timestamp BEFORE UPDATE ON public.audit_session_agencies FOR EACH ROW EXECUTE PROCEDURE update_timestamp_column();
