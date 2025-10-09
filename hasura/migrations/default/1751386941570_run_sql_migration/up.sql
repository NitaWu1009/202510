-- 表格註解
COMMENT ON TABLE public.cyber_attack_defense_exercise_management IS '網路攻防演練管理總表';

-- 欄位註解
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.id IS '主鍵 ID';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.year IS '年度';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.authority_name IS '機關名稱';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.type_name IS '機關別';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.authority_id IS '機關 ID（外鍵）';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.exercise_type IS '演練類型';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.fill_start_date IS '填寫起始日';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.fill_end_date IS '填寫截止日';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.fill_status IS '是否已完成填寫';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.fill_date IS '實際填寫日';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.mail_sent_at IS '寄信時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.last_submit_at IS '最後送出時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.created_at IS '建立時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.updated_at IS '更新時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_management.is_deleted IS '是否已刪除';
