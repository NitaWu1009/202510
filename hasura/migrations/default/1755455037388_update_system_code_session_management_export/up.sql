UPDATE system_logs
SET code = 'session_management_export'
WHERE code = 'audit_session_export_success' OR code = 'audit_session_export_fail';
