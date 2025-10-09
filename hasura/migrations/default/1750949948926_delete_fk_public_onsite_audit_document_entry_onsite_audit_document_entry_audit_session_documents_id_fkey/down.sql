alter table "public"."onsite_audit_document_entry"
  add constraint "onsite_audit_document_entry_audit_session_documents_id_fkey"
  foreign key ("audit_session_documents_id")
  references "public"."audit_session_documents"
  ("id") on update restrict on delete restrict;
