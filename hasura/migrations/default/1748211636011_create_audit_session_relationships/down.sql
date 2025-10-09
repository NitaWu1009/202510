-- Drop triggers
DROP TRIGGER IF EXISTS update_audit_session_next_observers_timestamp ON public.audit_session_next_observers;
DROP TRIGGER IF EXISTS update_audit_session_next_committees_timestamp ON public.audit_session_next_committees;
DROP TRIGGER IF EXISTS update_audit_session_auditors_timestamp ON public.audit_session_auditors;
DROP TRIGGER IF EXISTS update_audit_session_other_workers_timestamp ON public.audit_session_other_workers;
DROP TRIGGER IF EXISTS update_audit_session_agencies_timestamp ON public.audit_session_agencies;

-- Drop tables
DROP TABLE IF EXISTS public.audit_session_next_observers;
DROP TABLE IF EXISTS public.audit_session_next_committees;
DROP TABLE IF EXISTS public.audit_session_auditors;
DROP TABLE IF EXISTS public.audit_session_other_workers;
DROP TABLE IF EXISTS public.audit_session_agencies;
