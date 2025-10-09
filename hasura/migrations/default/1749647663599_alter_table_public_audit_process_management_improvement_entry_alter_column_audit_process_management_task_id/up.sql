comment on column "public"."audit_process_management_improvement_entry"."audit_process_management_task_id" is E'管考作業作業id';
alter table "public"."audit_process_management_improvement_entry" rename column "audit_process_management_task_id" to "audit_process_management_status_id";
