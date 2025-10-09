alter table "public"."audit_report_generator" add column "is_hiding" boolean
 not null default 'false';
