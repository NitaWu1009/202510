alter table "public"."audit_process_management_status" add column "is_deleted" boolean
 not null default 'False';
