alter table "public"."technical_inspection_category" drop constraint "technical_inspection_category_type_id_fkey",
  add constraint "technical_inspection_category_type_id_fkey"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update restrict on delete restrict;
