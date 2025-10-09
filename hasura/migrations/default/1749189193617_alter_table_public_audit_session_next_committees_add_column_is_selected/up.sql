alter table "public"."audit_session_next_committees" add column "is_selected" boolean
 not null default 'false';
