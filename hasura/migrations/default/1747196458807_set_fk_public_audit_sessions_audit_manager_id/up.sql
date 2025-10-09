alter table "public"."audit_sessions"
  add constraint "audit_sessions_audit_manager_id_fkey"
  foreign key ("audit_manager_id")
  references "public"."auditor"
  ("id") on update no action on delete no action;
