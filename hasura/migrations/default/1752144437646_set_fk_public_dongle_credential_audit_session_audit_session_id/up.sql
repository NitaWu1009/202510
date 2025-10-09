alter table "public"."dongle_credential_audit_session"
  add constraint "dongle_credential_audit_session_audit_session_id_fkey"
  foreign key ("audit_session_id")
  references "public"."audit_sessions"
  ("id") on update cascade on delete cascade;
