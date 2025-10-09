alter table "public"."audit_logs"
  add constraint "audit_logs_audit_category_3_id_fkey"
  foreign key ("audit_category_3_id")
  references "public"."audit_categories"
  ("id") on update no action on delete no action;
