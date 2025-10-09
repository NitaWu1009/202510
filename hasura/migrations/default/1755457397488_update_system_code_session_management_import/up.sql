UPDATE system_logs
SET code = 'session_management_import'
WHERE code = 'audit_session_import_success' OR code = 'audit_session_import_fail';
