alter table "public"."onsite_audit_score_sheet"
  add constraint "onsite_audit_score_sheet_category_id_fkey"
  foreign key ("category_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
