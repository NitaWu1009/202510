COMMENT ON TABLE public.next_observers IS '下一位觀察員表，用於記錄下一位觀察員的相關資訊';

COMMENT ON COLUMN public.next_observers.id IS '主鍵';
COMMENT ON COLUMN public.next_observers.authority_id IS '外鍵，參考 authorities.id';
COMMENT ON COLUMN public.next_observers.job_title IS '職稱';
COMMENT ON COLUMN public.next_observers.is_security_person IS '是否為資安專職人員';
COMMENT ON COLUMN public.next_observers.security_category IS '主辦/協辦資安業務';
COMMENT ON COLUMN public.next_observers.years_of_security_experience IS '主辦/協辦資安業務年資';
COMMENT ON COLUMN public.next_observers.years_of_security_audit IS '資安稽核年資';
COMMENT ON COLUMN public.next_observers.certificates IS '持有證照';
COMMENT ON COLUMN public.next_observers.is_selected IS '是否入選';
COMMENT ON COLUMN public.next_observers.dimension_id IS '構面';
COMMENT ON COLUMN public.next_observers.is_ai_recommend IS '是否由 AI 推薦';
COMMENT ON COLUMN public.next_observers.is_agree IS '是否同意擔任';
COMMENT ON COLUMN public.next_observers.recommended_observer_id IS '推薦觀察員';
COMMENT ON COLUMN public.next_observers.year IS '年度';
COMMENT ON COLUMN public.next_observers.created_at IS '建立時間';
COMMENT ON COLUMN public.next_observers.updated_at IS '更新時間';
COMMENT ON COLUMN public.next_observers.updated_by IS '更新者';