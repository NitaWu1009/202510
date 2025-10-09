alter table "public"."onsite_audit_document_entry"
  add constraint "onsite_audit_document_entry_checklist_item_id_fkey"
  foreign key ("checklist_item_id")
  references "public"."checklist_item"
  ("id") on update restrict on delete restrict;
