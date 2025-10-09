comment on column "public"."audit_process_management_task_agencies"."user_id" is E'管考作業-機關聯絡人';
alter table "public"."audit_process_management_task_agencies" alter column "user_id" drop not null;
alter table "public"."audit_process_management_task_agencies" add column "user_id" uuid;
