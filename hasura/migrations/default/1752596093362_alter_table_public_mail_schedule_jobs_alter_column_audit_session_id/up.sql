comment on column "public"."mail_schedule_jobs"."audit_session_id" is E'對應的 table.id, audit_session_notifications, cyber_security_status_report, pre_audit_committee, pre_audit_observer, pre_audit_committee_visitor -> audit_session_id';
alter table "public"."mail_schedule_jobs" rename column "audit_session_id" to "resource_id";
