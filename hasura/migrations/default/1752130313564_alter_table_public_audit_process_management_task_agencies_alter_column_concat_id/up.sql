comment on column "public"."audit_process_management_task_agencies"."concat_id" is E'聯絡人的 id，null: 下方可自填姓名的聯絡人、 not null: 上方從 table user帶上來的主要聯絡人';
alter table "public"."audit_process_management_task_agencies" rename column "concat_id" to "user_id";
