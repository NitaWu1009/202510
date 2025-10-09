UPDATE phrases SET name = '技術檢測、實地稽核' WHERE code = 'audit_method' AND "order" = 2;
DELETE FROM phrases WHERE code = 'audit_method' AND "order" = 3;
