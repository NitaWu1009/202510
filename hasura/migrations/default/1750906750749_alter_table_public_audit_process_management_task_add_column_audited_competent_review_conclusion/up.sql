alter table "public"."audit_process_management_task" add column "audited_competent_review_conclusion" integer
 not null default '0';
