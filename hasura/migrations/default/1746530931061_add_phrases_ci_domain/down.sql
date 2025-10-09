-- 刪除組別 (Audit Group) 資料
DELETE FROM phrases 
WHERE code = 'audit_group' 
AND name IN ('醫學', '行政', '消防');

-- 刪除稽核方式 (Audit Method) 資料
DELETE FROM phrases 
WHERE code = 'audit_method' 
AND name IN ('實地稽核', '技術檢測');

-- 刪除稽核類型 (Audit Category) 資料
DELETE FROM phrases 
WHERE code = 'audit_category' 
AND name IN ('一般稽核', '專業稽核');

-- 刪除 CI 領域 (Critical Infrastructure Domain) 資料
DELETE FROM phrases 
WHERE code = 'ci_domain' 
AND name IN ('能源', '水資源', '通訊傳播', '交通', '銀行與金融', '緊急救援與醫院', '中央與地方政府機關', '高科技園區', '糧食');