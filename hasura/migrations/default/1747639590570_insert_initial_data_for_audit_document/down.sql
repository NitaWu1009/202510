-- Remove initial data from audit_document table
DELETE FROM audit_document
WHERE fpath LIKE 'audit_document/%/2025/%'
    AND is_deleted = false;