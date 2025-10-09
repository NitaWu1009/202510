alter table "public"."audit_sessions" add column "notify_status" boolean
 not null default 'False';
comment on column "public"."audit_sessions"."notify_status" is E'寄信狀態';