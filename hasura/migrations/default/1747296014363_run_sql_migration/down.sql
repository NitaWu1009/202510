ALTER TABLE audit_group_setting
ALTER COLUMN audit_group TYPE uuid USING audit_group::uuid;

ALTER TABLE audit_group_setting
RENAME COLUMN audit_group TO audit_group_id;
