alter table "public"."audit_categories"
  add constraint "audit_categories_parent_id_fkey2"
  foreign key ("parent_id")
  references "public"."audit_categories"
  ("id") on update no action on delete no action;
