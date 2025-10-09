alter table "public"."audit_email" drop constraint "fk_audit_email_type_id",
  add constraint "audit_email_type_id_fkey"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update cascade on delete cascade;
