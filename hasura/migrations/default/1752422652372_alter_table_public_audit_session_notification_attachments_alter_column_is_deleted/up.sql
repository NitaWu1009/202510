alter table "public"."audit_session_notification_attachments" alter column "is_deleted" set default 'False';
alter table "public"."audit_session_notification_attachments" alter column "is_deleted" set not null;
