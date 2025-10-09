CREATE TABLE public.second_party_audit_report_management (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  year INTEGER NOT NULL,                                 -- 年度
  authority_name VARCHAR NOT NULL,                       -- 機關名稱
  type_name VARCHAR NOT NULL,                            -- 機關別

  fill_start_date DATE NOT NULL,                         -- 填寫起始日
  fill_end_date DATE NOT NULL,                           -- 填寫截止日
  fill_status BOOLEAN NOT NULL DEFAULT FALSE,            -- 是否已填完 (false = 填寫中, true = 完成)
  fill_date DATE,                                        -- 實際填寫日

  mail_sent_at TIMESTAMP,                                -- 寄信時間
  last_submit_at TIMESTAMP,                              -- 最後送出時間
  is_overdue BOOLEAN NOT NULL DEFAULT FALSE,             -- 是否逾期

  created_at TIMESTAMP DEFAULT now(),
  updated_at TIMESTAMP DEFAULT now(),
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE              -- 是否已刪除
);

-- 欄位描述
COMMENT ON TABLE public.second_party_audit_report_management IS '第二方稽核報告管理';

COMMENT ON COLUMN public.second_party_audit_report_management.id IS '第二方稽核報告管理ID';
COMMENT ON COLUMN public.second_party_audit_report_management.year IS '年度（民國年）';
COMMENT ON COLUMN public.second_party_audit_report_management.authority_name IS '機關名稱';
COMMENT ON COLUMN public.second_party_audit_report_management.type_name IS '機關別';

COMMENT ON COLUMN public.second_party_audit_report_management.fill_start_date IS '填寫起始日';
COMMENT ON COLUMN public.second_party_audit_report_management.fill_end_date IS '填寫截止日';
COMMENT ON COLUMN public.second_party_audit_report_management.fill_status IS '是否已完成填寫（false：填寫中，true：已完成）';
COMMENT ON COLUMN public.second_party_audit_report_management.fill_date IS '實際填寫日';

COMMENT ON COLUMN public.second_party_audit_report_management.mail_sent_at IS '寄信時間';
COMMENT ON COLUMN public.second_party_audit_report_management.last_submit_at IS '最後送出時間';
COMMENT ON COLUMN public.second_party_audit_report_management.is_overdue IS '是否逾期（false：未逾期，true：已逾期）';

COMMENT ON COLUMN public.second_party_audit_report_management.created_at IS '建立時間';
COMMENT ON COLUMN public.second_party_audit_report_management.updated_at IS '更新時間';
COMMENT ON COLUMN public.second_party_audit_report_management.is_deleted IS '是否已刪除';
