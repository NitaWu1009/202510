-- Create committee_attachment table
CREATE TABLE public.committee_attachment (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    committee_id UUID NOT NULL,
    "type" TEXT NOT NULL,
    audit_year INTEGER NOT NULL,
    fname TEXT NOT NULL,
    fpath text NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    FOREIGN KEY ("committee_id") REFERENCES "public"."committee"("id") ON UPDATE RESTRICT ON DELETE CASCADE
);

-- Add comment
COMMENT ON TABLE public.committee_attachment IS '稽核委員的個資同意書或保密切結書';

-- Add comments for columns
COMMENT ON COLUMN public.committee_attachment.id IS '附件唯一識別碼';
COMMENT ON COLUMN public.committee_attachment.committee_id IS '關聯的稽核委員 ID';
COMMENT ON COLUMN public.committee_attachment."type" IS '附件類型';
COMMENT ON COLUMN public.committee_attachment.audit_year IS '稽核年度';
COMMENT ON COLUMN public.committee_attachment.fname IS '檔案名稱';
COMMENT ON COLUMN public.committee_attachment.fpath IS '檔案路徑';
COMMENT ON COLUMN public.committee_attachment.created_at IS '建立時間';
COMMENT ON COLUMN public.committee_attachment.updated_at IS '更新時間';

-- Create index
CREATE INDEX committee_attachment_committee_id_idx ON public.committee_attachment (committee_id);

