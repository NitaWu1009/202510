alter table "public"."audit_group_setting"
  add constraint "audit_group_setting_audit_group_id_fkey"
  foreign key ("audit_group_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
