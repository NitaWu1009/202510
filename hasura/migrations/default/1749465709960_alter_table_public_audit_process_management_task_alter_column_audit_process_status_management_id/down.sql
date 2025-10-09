alter table "public"."audit_process_management_task" rename column "audit_process_management_status_id" to "audit_process_status_management_id";
comment on column "public"."audit_process_management_task"."audit_process_status_management_id" is NULL;
