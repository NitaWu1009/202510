alter table "public"."audit_session_notification_attachments" alter column "is_deleted" drop not null;
ALTER TABLE "public"."audit_session_notification_attachments" ALTER COLUMN "is_deleted" drop default;
