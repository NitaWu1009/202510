-- Add comments
COMMENT ON TABLE public.next_committee_session_inquiries IS '稽核場次委員意願調查';
COMMENT ON COLUMN public.next_committee_session_inquiries.id IS '編號';
COMMENT ON COLUMN public.next_committee_session_inquiries.next_committee_id IS '推薦人';
COMMENT ON COLUMN public.next_committee_session_inquiries.audit_session_id IS '稽核場次ID';
COMMENT ON COLUMN public.next_committee_session_inquiries.is_replied IS '是否已回覆';
COMMENT ON COLUMN public.next_committee_session_inquiries.year IS '年度';
COMMENT ON COLUMN public.next_committee_session_inquiries.created_at IS '建立時間';
COMMENT ON COLUMN public.next_committee_session_inquiries.updated_at IS '更新時間';
COMMENT ON COLUMN public.next_committee_session_inquiries.updated_by IS '更新者';

COMMENT ON TABLE public.next_observer_session_inquiries IS '稽核場次觀察員意願調查';
COMMENT ON COLUMN public.next_observer_session_inquiries.id IS '編號';
COMMENT ON COLUMN public.next_observer_session_inquiries.next_observer_id IS '推薦人';
COMMENT ON COLUMN public.next_observer_session_inquiries.audit_session_id IS '稽核場次ID';
COMMENT ON COLUMN public.next_observer_session_inquiries.is_replied IS '是否已回覆';
COMMENT ON COLUMN public.next_observer_session_inquiries.year IS '年度';
COMMENT ON COLUMN public.next_observer_session_inquiries.created_at IS '建立時間';
COMMENT ON COLUMN public.next_observer_session_inquiries.updated_at IS '更新時間';
COMMENT ON COLUMN public.next_observer_session_inquiries.updated_by IS '更新者';
