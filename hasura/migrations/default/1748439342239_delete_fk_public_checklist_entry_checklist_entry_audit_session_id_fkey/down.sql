alter table "public"."checklist_entry"
  add constraint "checklist_entry_audit_session_id_fkey"
  foreign key ("audit_session_id")
  references "public"."audit_sessions"
  ("id") on update restrict on delete restrict;
