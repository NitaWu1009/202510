CREATE TABLE public.second_party_audit_contents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    second_party_audit_report_id UUID NOT NULL REFERENCES second_party_audit_report(id) ON DELETE CASCADE,

    audit_dimension TEXT,       -- 稽核構面
    audit_content TEXT,         -- 稽核內容說明

    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    is_deleted BOOLEAN DEFAULT false
);
