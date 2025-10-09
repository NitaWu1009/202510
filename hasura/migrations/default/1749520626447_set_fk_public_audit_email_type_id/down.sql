alter table "public"."audit_email" drop constraint "audit_email_type_id_fkey",
  add constraint "fk_audit_email_type_id"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update no action on delete no action;
