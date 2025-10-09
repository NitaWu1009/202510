ALTER TABLE onsite_audit_score_sheet
RENAME COLUMN category TO category_id;

ALTER TABLE onsite_audit_score_sheet
ALTER COLUMN category_id TYPE UUID
USING category_id::uuid;
