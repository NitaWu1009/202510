CREATE TABLE public.cyber_attack_defense_exercise_agency_contact (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- 機關聯絡人表id
    authority_name VARCHAR, -- 機關名稱
    information_security_maintenance_vendors VARCHAR, -- 資安維運廠商
    contact_person_1_name VARCHAR, -- 機關聯絡人1名稱
    contact_person_1_phone VARCHAR, -- 機關聯絡人1電話
    contact_person_1_email VARCHAR, -- 機關聯絡人1信箱
    contact_person_2_name VARCHAR, -- 機關聯絡人2名稱
    contact_person_2_phone VARCHAR, -- 機關聯絡人2電話
    contact_person_2_email VARCHAR, -- 機關聯絡人2信箱
    "order" INT, -- 順序
    cyber_attack_defense_exercise_management_id UUID REFERENCES cyber_attack_defense_exercise_management(id), -- 外鍵：網路攻防演練管理id
    created_at TIMESTAMPTZ DEFAULT now(), -- 建立時間
    updated_at TIMESTAMPTZ DEFAULT now(), -- 更新時間
    is_deleted BOOLEAN DEFAULT FALSE -- 是否已刪除
);

COMMENT ON TABLE public.cyber_attack_defense_exercise_agency_contact IS '網路攻防演練機關聯絡人表';
