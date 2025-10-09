CREATE TABLE public.cyber_attack_defense_exercise_management (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- 網路攻防演練管理id
    year INT, -- 年度（民國年）
    authority_name VARCHAR, -- 機關名稱
    type_name VARCHAR, -- 機關別
    authority_id UUID, -- 機關id
    exercise_type VARCHAR, -- 演練類型
    fill_start_date DATE, -- 填寫起始日
    fill_end_date DATE, -- 填寫截止日
    fill_status BOOLEAN DEFAULT FALSE, -- 是否已完成填寫
    fill_date DATE, -- 實際填寫日
    mail_sent_at TIMESTAMP, -- 寄信時間
    last_submit_at TIMESTAMP, -- 最後送出時間
    created_at TIMESTAMPTZ DEFAULT now(), -- 建立時間
    updated_at TIMESTAMPTZ DEFAULT now(), -- 更新時間
    is_deleted BOOLEAN DEFAULT FALSE -- 是否已刪除
);

COMMENT ON TABLE public.cyber_attack_defense_exercise_management IS '網路攻防演練管理';
