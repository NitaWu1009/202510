comment on column "public"."audit_process_management_improvement_entry"."audit_session_id" is E'管考作業 id';
alter table "public"."audit_process_management_improvement_entry" rename column "audit_session_id" to "audit_process_management_task_id";
