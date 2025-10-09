alter table "public"."audit_session_next_observations" add column "is_selected" boolean
 not null default 'False';
