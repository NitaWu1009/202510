-- Remove initial data for observer session score weight
DELETE FROM observer_session_score_weight
WHERE type_id IN (
        SELECT id
        FROM audit_document_mgmt
        WHERE code = 'observer_session_score_weight'
            AND year = 2025
            AND is_deleted = false
    );