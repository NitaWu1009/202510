CREATE FUNCTION public.is_overdue(report public.second_party_audit_report_management)
RETURNS boolean AS $$
BEGIN
  RETURN (
    report.fill_status = FALSE
    AND CURRENT_DATE > report.fill_end_date
  );
END;
$$ LANGUAGE plpgsql STABLE;
