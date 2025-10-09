alter table "public"."audit_report_generator" rename column "is_editable" to "is_collaborative";
comment on column "public"."audit_report_generator"."is_collaborative" is E'是否可共編, true-可以共編, false-無法共編';
