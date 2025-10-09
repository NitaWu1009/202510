-- Insert initial data for observer session score weight
WITH doc_type AS (
    SELECT id
    FROM audit_document_mgmt
    WHERE code = 'observer_session_score_weight'
        AND year = 2025
        AND is_deleted = false
)
INSERT INTO observer_session_score_weight (
        type_id,
        subjective_weight,
        objective_weight
    )
SELECT id as type_id,
    50 as subjective_weight,
    -- Default subjective weight of 50%
    50 as objective_weight -- Default objective weight of 50%
FROM doc_type;