alter table "public"."audit_document" drop constraint "audit_document_type_id_fkey",
  add constraint "fk_audit_document_mgmt"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update no action on delete no action;
