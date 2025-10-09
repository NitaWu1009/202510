-- 表格註解
COMMENT ON TABLE public.cyber_attack_defense_exercise_se_excluded_ips IS '網路攻防演練社交工程演練預先排除Public IP機關資訊';

-- 欄位註解
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.id IS '主鍵 ID';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.authority_name IS '機關名稱';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.editor IS '填表人';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.editor_contact_phone IS '聯絡電話';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.secondary_contact_name IS '次要聯絡人';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.secondary_contact_phone IS '聯絡電話';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.cyber_attack_defense_exercise_management_id IS '網路攻防演練管理 ID';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.created_at IS '建立時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.updated_at IS '更新時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_se_excluded_ips.is_deleted IS '是否已刪除';
