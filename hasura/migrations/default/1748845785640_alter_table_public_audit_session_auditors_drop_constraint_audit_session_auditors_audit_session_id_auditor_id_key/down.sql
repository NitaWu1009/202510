alter table "public"."audit_session_auditors" add constraint "audit_session_auditors_auditor_id_audit_session_id_key" unique ("auditor_id", "audit_session_id");
