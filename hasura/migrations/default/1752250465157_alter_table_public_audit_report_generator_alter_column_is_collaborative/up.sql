comment on column "public"."audit_report_generator"."is_collaborative" is E'是否可編輯, true-可以編輯, false-無法編輯';
alter table "public"."audit_report_generator" rename column "is_collaborative" to "is_editable";
