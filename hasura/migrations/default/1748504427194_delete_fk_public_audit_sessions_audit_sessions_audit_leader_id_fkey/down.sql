alter table "public"."audit_sessions"
  add constraint "audit_sessions_audit_leader_id_fkey"
  foreign key ("audit_leader_id")
  references "public"."committee"
  ("id") on update no action on delete no action;
