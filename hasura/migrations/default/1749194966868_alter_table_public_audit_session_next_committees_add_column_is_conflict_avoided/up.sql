alter table "public"."audit_session_next_committees" add column "is_conflict_avoided" boolean
 not null default 'false';
