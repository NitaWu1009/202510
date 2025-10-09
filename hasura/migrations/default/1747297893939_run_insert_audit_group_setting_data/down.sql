-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- INSERT INTO audit_group_setting (name, year) VALUES
--   ('醫學', 2025),
--   ('行政', 2025),
--   ('消防', 2025);
DELETE FROM audit_group_setting
WHERE year = 2025
  AND name IN ('醫學', '行政', '消防');
