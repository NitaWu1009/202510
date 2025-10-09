CREATE TABLE public.cyber_attack_defense_exercise_agency_ipv4 (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- IPv4 表id
    ip_start INET, -- 網段第一個IP
    ip_end INET, -- 網段最後IP
    "order" INT, -- 順序
    cyber_attack_defense_exercise_management_id UUID REFERENCES cyber_attack_defense_exercise_management(id), -- 外鍵：網路攻防演練管理id
    created_at TIMESTAMPTZ DEFAULT now(), -- 建立時間
    updated_at TIMESTAMPTZ DEFAULT now(), -- 更新時間
    is_deleted BOOLEAN DEFAULT FALSE -- 是否刪除
);

COMMENT ON TABLE public.cyber_attack_defense_exercise_agency_ipv4 IS '網路攻防演練IPv4表';
