DELETE FROM authorities
WHERE id NOT IN (
    SELECT id FROM (
        SELECT DISTINCT ON (authority_name)
               id
        FROM authorities
        ORDER BY authority_name, created_at DESC
    ) AS keep
);
