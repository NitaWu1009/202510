alter table "public"."auditor"
  add constraint "auditor_status_fkey"
  foreign key ("status")
  references "public"."phrases"
  ("id") on update no action on delete no action;
