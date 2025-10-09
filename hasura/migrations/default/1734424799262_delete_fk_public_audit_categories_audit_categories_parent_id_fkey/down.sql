alter table "public"."audit_categories"
  add constraint "audit_categories_parent_id_fkey"
  foreign key ("parent_id")
  references "public"."authorities"
  ("id") on update no action on delete no action;
