-- Add new address fields to audit_sessions table
ALTER TABLE public.audit_sessions
ADD COLUMN IF NOT EXISTS meet_addr_city text,
ADD COLUMN IF NOT EXISTS meet_addr_dist text,
ADD COLUMN IF NOT EXISTS meet_addr_road text;