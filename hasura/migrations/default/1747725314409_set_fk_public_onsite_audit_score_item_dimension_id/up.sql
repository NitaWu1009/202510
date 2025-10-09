alter table "public"."onsite_audit_score_item"
  add constraint "onsite_audit_score_item_dimension_id_fkey"
  foreign key ("dimension_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
