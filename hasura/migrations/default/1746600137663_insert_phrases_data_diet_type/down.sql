-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- INSERT INTO phrases (code, name, "order", is_active, updated_by, created_at, updated_at) VALUES
-- ('diet_type', '葷', 1, true, 'system', '2025-04-13 15:00:00', '2025-04-13 15:00:00'),
-- ('diet_type', '素', 2, true, 'system', '2025-04-13 15:00:00', '2025-04-13 15:00:00');

DELETE FROM phrases WHERE code = 'diet_type' AND name IN ('葷', '素');
