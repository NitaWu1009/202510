CREATE TABLE public.second_party_audit_improvement_summaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    second_party_audit_report_id UUID NOT NULL REFERENCES second_party_audit_report(id) ON DELETE CASCADE,

    authority_id UUID,
    authority_name VARCHAR,
    improvement_completed BOOLEAN,             -- 是否已完成改善
    item_count INTEGER NOT NULL,               -- 幾項待改善
    target_year INTEGER NOT NULL,              -- 預計完成年份
    target_month INTEGER NOT NULL CHECK (target_month BETWEEN 1 AND 12), -- 預計完成月份
    note TEXT,

    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    is_deleted BOOLEAN DEFAULT false
);
