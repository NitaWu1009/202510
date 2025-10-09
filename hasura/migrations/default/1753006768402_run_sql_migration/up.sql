CREATE TABLE public.second_party_audit_improvement_summary (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),                             -- 主鍵 ID
    audit_dimension VARCHAR NOT NULL,                                     -- 稽核構面
    order_num INTEGER NOT NULL,                                                -- 順序
    improvement_items VARCHAR NOT NULL,                                  -- 待改善事項
    audit_code VARCHAR,                                                   -- 稽核項目代碼（可選）
    corrective_action VARCHAR,                                           -- 改善措施（可選）
    estimated_completion_date DATE,                                            -- 預計完成日期（可選）
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),                             -- 建立時間
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),                             -- 更新時間
    is_deleted BOOLEAN NOT NULL DEFAULT false                                  -- 軟刪除欄位
);
