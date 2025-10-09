CREATE TABLE public.cyber_attack_defense_exercise_excluded_system_inventory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- 預先排除清冊id
    "order" INT NOT NULL, -- 順序
    affiliated_agency VARCHAR, -- 所屬機關
    affiliated_unit VARCHAR, -- 所屬單位
    external_ip_address_system_device INET, -- 對外IP
    ict_system_classification INT, -- 資通系統分級
    system_vendor VARCHAR, -- 系統建置廠商
    system_or_device_name VARCHAR, -- 系統或設備名稱
    system_url TEXT, -- 系統路徑
    excluded_reason TEXT, -- 排除理由
    cyber_attack_defense_exercise_management_id UUID REFERENCES cyber_attack_defense_exercise_management(id), -- 外鍵：網路攻防演練管理id
    created_at TIMESTAMPTZ DEFAULT now(), -- 建立時間
    updated_at TIMESTAMPTZ DEFAULT now(), -- 更新時間
    is_deleted BOOLEAN DEFAULT FALSE -- 是否刪除
);

COMMENT ON TABLE public.cyber_attack_defense_exercise_excluded_system_inventory IS '網路攻防演練預先排除系統清冊';
