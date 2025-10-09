alter table "public"."audit_process_management_improvement_entry"
  add constraint "audit_process_management_improvement_entry_audit_process_man"
  foreign key ("audit_process_management_status_id")
  references "public"."audit_process_management_status"
  ("id") on update restrict on delete restrict;
