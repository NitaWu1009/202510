alter table "public"."audit_session_next_committees" add constraint "audit_session_next_committees_next_committees_id_audit_session_id_key" unique ("next_committees_id", "audit_session_id");
