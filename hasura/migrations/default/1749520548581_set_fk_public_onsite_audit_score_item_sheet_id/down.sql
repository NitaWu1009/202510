alter table "public"."onsite_audit_score_item" drop constraint "onsite_audit_score_item_sheet_id_fkey",
  add constraint "onsite_audit_score_item_sheet_id_fkey"
  foreign key ("sheet_id")
  references "public"."onsite_audit_score_sheet"
  ("id") on update restrict on delete restrict;
