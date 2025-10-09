CREATE OR REPLACE VIEW "public"."audit_session_group" AS 
 SELECT (EXTRACT(year FROM s.on_site_audit_date))::integer AS year,
    s.audit_group_id,
    count(*) AS event_count
   FROM (audit_sessions s
     JOIN audit_group_setting g ON (((s.audit_group_id = g.id) AND ((EXTRACT(year FROM s.on_site_audit_date))::integer = g.year))))
  GROUP BY ((EXTRACT(year FROM s.on_site_audit_date))::integer), s.audit_group_id
  ORDER BY ((EXTRACT(year FROM s.on_site_audit_date))::integer) DESC, s.audit_group_id;
