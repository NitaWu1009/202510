alter table "public"."technical_inspection_entry"
  add constraint "technical_inspection_entry_audit_session_id_fkey"
  foreign key ("audit_session_id")
  references "public"."audit_sessions"
  ("id") on update restrict on delete restrict;
