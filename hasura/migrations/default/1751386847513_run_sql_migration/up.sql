-- 表格註解
COMMENT ON TABLE public.cyber_attack_defense_exercise_excluded_system_inventory IS '網路攻防演練預先排除系統清冊';

-- 欄位註解
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.id IS '主鍵 ID';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.order_num IS '順序';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.affiliated_agency IS '所屬機關';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.affiliated_unit IS '所屬單位';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.external_ip_address_system_device IS '系統或設備對外 IP';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.ict_system_classification IS '資通系統分級';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.system_vendor IS '系統建置廠商';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.system_or_device_name IS '系統名稱或連網設備名稱';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.system_url IS '系統對外連結網址';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.excluded_reason IS '排除原因';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.cyber_attack_defense_exercise_management_id IS '網路攻防演練管理 ID（外鍵）';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.created_at IS '建立時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.updated_at IS '更新時間';
COMMENT ON COLUMN public.cyber_attack_defense_exercise_excluded_system_inventory.is_deleted IS '是否已刪除';
