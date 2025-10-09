alter table "public"."audit_session_next_observers" add column "is_selected" boolean
 not null default 'false';
