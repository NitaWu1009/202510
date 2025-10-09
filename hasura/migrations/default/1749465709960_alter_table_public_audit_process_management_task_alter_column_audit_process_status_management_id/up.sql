comment on column "public"."audit_process_management_task"."audit_process_status_management_id" is E'管考狀態 id';
alter table "public"."audit_process_management_task" rename column "audit_process_status_management_id" to "audit_process_management_status_id";
