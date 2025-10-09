UPDATE data_search t2
SET authority_id = latest.id
FROM (
    SELECT DISTINCT ON (authority_name)
           authority_name,
           id
    FROM authorities
    ORDER BY authority_name, created_at DESC
) AS latest
JOIN authorities old ON old.authority_name = latest.authority_name
WHERE t2.authority_id = old.id
  AND old.id <> latest.id;
