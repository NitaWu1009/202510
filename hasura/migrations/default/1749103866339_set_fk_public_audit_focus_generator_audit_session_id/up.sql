alter table "public"."audit_focus_generator"
  add constraint "audit_focus_generator_audit_session_id_fkey"
  foreign key ("audit_session_id")
  references "public"."audit_sessions"
  ("id") on update restrict on delete restrict;
