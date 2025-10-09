alter table "public"."audit_process_management_improvement_entry"
  add constraint "audit_process_management_improvement_entr_audit_session_id_fkey"
  foreign key ("audit_process_management_task_id")
  references "public"."audit_sessions"
  ("id") on update restrict on delete restrict;
