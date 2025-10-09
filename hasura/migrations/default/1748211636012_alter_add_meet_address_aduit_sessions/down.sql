-- Remove address fields from audit_sessions table
ALTER TABLE public.audit_sessions
DROP COLUMN IF EXISTS meet_addr_city,
DROP COLUMN IF EXISTS meet_addr_dist,
DROP COLUMN IF EXISTS meet_addr_road;