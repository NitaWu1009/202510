alter table "public"."onsite_audit_score_sheet" drop constraint "onsite_audit_score_sheet_type_id_fkey",
  add constraint "onsite_audit_score_sheet_type_id_fkey"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update restrict on delete restrict;
