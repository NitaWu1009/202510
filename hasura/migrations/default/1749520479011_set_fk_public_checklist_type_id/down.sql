alter table "public"."checklist" drop constraint "checklist_type_id_fkey",
  add constraint "checklist_type_id_fkey"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update restrict on delete restrict;
