CREATE TABLE public.cyber_attack_defense_exercise_excluded_public_ip_list (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- 主鍵 ID
    order_num INTEGER, -- 順序
    ip INET, -- Public IP
    note VARCHAR, -- 說明
    cyber_attack_defense_exercise_management_id UUID REFERENCES cyber_attack_defense_exercise_management(id), -- 外鍵：網路攻防演練管理 ID
    created_at TIMESTAMPTZ DEFAULT now(), -- 建立時間
    updated_at TIMESTAMPTZ DEFAULT now(), -- 更新時間
    is_deleted BOOLEAN DEFAULT FALSE -- 是否已刪除
);
