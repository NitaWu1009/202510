alter table "public"."audit_process_management_task" add column "is_deleted" boolean
 not null default 'False';
