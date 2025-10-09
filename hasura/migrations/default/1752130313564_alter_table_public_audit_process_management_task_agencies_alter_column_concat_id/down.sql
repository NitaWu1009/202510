alter table "public"."audit_process_management_task_agencies" rename column "user_id" to "concat_id";
comment on column "public"."audit_process_management_task_agencies"."concat_id" is E'已有的聯絡人id';
