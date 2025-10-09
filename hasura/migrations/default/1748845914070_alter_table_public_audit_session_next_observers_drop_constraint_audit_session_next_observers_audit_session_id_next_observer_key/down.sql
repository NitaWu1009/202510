alter table "public"."audit_session_next_observers" add constraint "audit_session_next_observers_next_observers_id_audit_session_id_key" unique ("next_observers_id", "audit_session_id");
