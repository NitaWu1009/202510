ALTER TABLE checklist
RENAME COLUMN category TO category_id;

ALTER TABLE checklist
ALTER COLUMN category_id TYPE UUID
USING category_id::uuid;
