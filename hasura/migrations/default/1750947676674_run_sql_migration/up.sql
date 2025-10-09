CREATE FUNCTION public.get_final_content(report_content public.audit_report_generator)
RETURNS text AS $$
BEGIN
  IF report_content.corrections_content IS NOT NULL AND trim(report_content.corrections_content) <> '' THEN
    RETURN report_content.corrections_content;
  ELSE
    RETURN report_content.content;
  END IF;
END;
$$ LANGUAGE plpgsql STABLE;
