alter table "public"."mail_schedule_jobs" rename column "resource_id" to "audit_session_id";
comment on column "public"."mail_schedule_jobs"."audit_session_id" is E'稽核場次';
