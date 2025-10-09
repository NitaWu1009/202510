alter table "public"."audit_sessions"
  add constraint "audit_sessions_audit_group_id_fkey"
  foreign key ("audit_group_id")
  references "public"."audit_group_setting"
  ("id") on update restrict on delete restrict;
