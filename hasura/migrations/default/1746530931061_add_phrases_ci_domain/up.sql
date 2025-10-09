-- CI 領域 (Critical Infrastructure Domain)
INSERT INTO phrases (code, name, "order", updated_by, created_at, updated_at) VALUES
    ('ci_domain', '能源', '1', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '水資源', '2', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '通訊傳播', '3', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '交通', '4', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '銀行與金融', '5', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '緊急救援與醫院', '6', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '中央與地方政府機關', '7', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '高科技園區', '8', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('ci_domain', '糧食', '9', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00');

-- 稽核類型 (Audit Category)
INSERT INTO phrases (code, name, "order", updated_by, created_at, updated_at) VALUES
    ('audit_category', '一般稽核', '1', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('audit_category', '專業稽核', '2', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00');

-- 稽核方式 (Audit Method)
INSERT INTO phrases (code, name, "order", updated_by, created_at, updated_at) VALUES
    ('audit_method', '實地稽核', '1', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('audit_method', '技術檢測', '2', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('audit_method', '實地稽核', '3', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00');

-- 組別 (Audit Group)
INSERT INTO phrases (code, name, "order", updated_by, created_at, updated_at) VALUES
    ('audit_group', '醫學', '1', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('audit_group', '行政', '2', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00'),
    ('audit_group', '消防', '3', 'system', '2025-05-06T15:00:00+00:00', '2025-05-06T15:00:00+00:00');