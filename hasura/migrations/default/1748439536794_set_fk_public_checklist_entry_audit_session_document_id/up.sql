alter table "public"."checklist_entry"
  add constraint "checklist_entry_audit_session_document_id_fkey"
  foreign key ("audit_session_document_id")
  references "public"."audit_session_documents"
  ("id") on update restrict on delete restrict;
