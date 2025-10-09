alter table "public"."audit_session_next_observations" add column "is_replied" boolean
 not null default 'False';
