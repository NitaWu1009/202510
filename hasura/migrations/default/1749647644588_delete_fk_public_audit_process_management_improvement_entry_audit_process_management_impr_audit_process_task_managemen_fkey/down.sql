alter table "public"."audit_process_management_improvement_entry"
  add constraint "audit_process_management_impr_audit_process_task_managemen_fkey"
  foreign key ("audit_process_management_task_id")
  references "public"."audit_process_management_task"
  ("id") on update restrict on delete restrict;
