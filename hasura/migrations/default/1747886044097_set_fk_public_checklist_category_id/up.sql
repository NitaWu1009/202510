alter table "public"."checklist"
  add constraint "checklist_category_id_fkey"
  foreign key ("category_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
