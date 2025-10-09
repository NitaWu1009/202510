alter table "public"."audit_sessions" add column "is_report_view" boolean
 not null default 'false';
