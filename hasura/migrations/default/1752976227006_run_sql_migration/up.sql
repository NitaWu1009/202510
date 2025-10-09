CREATE TABLE public.second_party_audit_nonpublic_orgs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    second_party_audit_report_id UUID NOT NULL REFERENCES second_party_audit_report(id) ON DELETE CASCADE,

    authority_id UUID,
    authority_name VARCHAR,
    audit_start_date DATE,
    audit_end_date DATE,
    improvement_completed BOOLEAN,             -- 是否已完成改善
    info_security_duty_level VARCHAR,
    managed_identity VARCHAR,

    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    is_deleted BOOLEAN DEFAULT false
);
