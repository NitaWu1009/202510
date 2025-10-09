alter table "public"."audit_process_management_improvement_entry" rename column "audit_process_management_task_id" to "audit_session_id";
comment on column "public"."audit_process_management_improvement_entry"."audit_session_id" is E'稽核場次id';
