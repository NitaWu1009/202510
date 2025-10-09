comment on column "public"."audit_process_management_task"."audited_competent_review_conclusion" is E'管考作業';
alter table "public"."audit_process_management_task" alter column "audited_competent_review_conclusion" set default 0;
alter table "public"."audit_process_management_task" alter column "audited_competent_review_conclusion" drop not null;
alter table "public"."audit_process_management_task" add column "audited_competent_review_conclusion" int4;
