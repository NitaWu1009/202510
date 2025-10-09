alter table "public"."technical_inspection_entry"
  add constraint "technical_inspection_entry_audit_session_document_id_fkey"
  foreign key ("audit_session_id")
  references "public"."audit_session_documents"
  ("id") on update restrict on delete restrict;
