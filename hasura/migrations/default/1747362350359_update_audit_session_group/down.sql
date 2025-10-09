-- Could not auto-generate a down migration.
-- Please write an appropriate down migration for the SQL below:
-- DROP VIEW IF EXISTS public.audit_session_group;
--
-- CREATE VIEW public.audit_session_group AS
-- SELECT
--   g.year,
--   g.id AS audit_group_id,
--   COUNT(s.id) AS event_count
-- FROM
--   audit_group_setting g
--   LEFT JOIN audit_sessions s
--     ON s.audit_group_id = g.id
--     AND EXTRACT(YEAR FROM s.on_site_audit_date)::integer = g.year
-- WHERE
--   g.is_deleted = false
-- GROUP BY
--   g.year,
--   g.id
-- ORDER BY
--   g.year DESC,
--   g.id;
CREATE OR REPLACE VIEW "public"."audit_session_group" AS 
 SELECT (EXTRACT(year FROM s.on_site_audit_date))::integer AS year,
    s.audit_group_id,
    count(*) AS event_count
   FROM (audit_sessions s
     JOIN audit_group_setting g ON (((s.audit_group_id = g.id) AND ((EXTRACT(year FROM s.on_site_audit_date))::integer = g.year))))
  GROUP BY ((EXTRACT(year FROM s.on_site_audit_date))::integer), s.audit_group_id
  ORDER BY ((EXTRACT(year FROM s.on_site_audit_date))::integer) DESC, s.audit_group_id;
