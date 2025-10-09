alter table "public"."audit_report_generator" add column "is_collaborative" boolean
 not null default 'true';
