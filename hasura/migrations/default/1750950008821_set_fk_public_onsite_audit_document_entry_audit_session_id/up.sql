alter table "public"."onsite_audit_document_entry"
  add constraint "onsite_audit_document_entry_audit_session_id_fkey"
  foreign key ("audit_session_id")
  references "public"."audit_sessions"
  ("id") on update restrict on delete restrict;
