alter table "public"."audit_document" drop constraint "fk_audit_document_mgmt",
  add constraint "audit_document_type_id_fkey"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update cascade on delete cascade;
