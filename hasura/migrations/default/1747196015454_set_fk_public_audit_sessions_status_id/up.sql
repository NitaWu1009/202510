alter table "public"."audit_sessions"
  add constraint "audit_sessions_status_id_fkey"
  foreign key ("status_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
