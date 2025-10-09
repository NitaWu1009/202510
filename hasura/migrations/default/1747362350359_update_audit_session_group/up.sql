DROP VIEW IF EXISTS public.audit_session_group;

CREATE VIEW public.audit_session_group AS
SELECT
  g.year,
  g.id AS audit_group_id,
  COUNT(s.id) AS event_count
FROM
  audit_group_setting g
  LEFT JOIN audit_sessions s
    ON s.audit_group_id = g.id
    AND EXTRACT(YEAR FROM s.on_site_audit_date)::integer = g.year
WHERE
  g.is_deleted = false
GROUP BY
  g.year,
  g.id
ORDER BY
  g.year DESC,
  g.id;
