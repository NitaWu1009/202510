-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- DROP VIEW "public"."audit_session_group";
CREATE OR REPLACE VIEW public.audit_session_group AS
SELECT
    EXTRACT(YEAR FROM s.on_site_audit_date)::INT AS year,
    s.audit_group_id,
    COUNT(*) AS event_count
FROM
    public.audit_sessions s
JOIN
    public.audit_group_setting g
    ON s.audit_group_id = g.audit_group_id
    AND EXTRACT(YEAR FROM s.on_site_audit_date)::INT = g.year
GROUP BY
    EXTRACT(YEAR FROM s.on_site_audit_date)::INT,
    s.audit_group_id
ORDER BY
    EXTRACT(YEAR FROM s.on_site_audit_date)::INT DESC,
    s.audit_group_id ASC;
