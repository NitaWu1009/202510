ALTER TABLE audit_group_setting
RENAME COLUMN audit_group_id TO audit_group;

ALTER TABLE audit_group_setting
ALTER COLUMN audit_group TYPE character varying USING audit_group::text;
