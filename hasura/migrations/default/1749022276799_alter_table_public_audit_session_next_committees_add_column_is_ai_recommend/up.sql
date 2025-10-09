alter table "public"."audit_session_next_committees" add column "is_ai_recommend" boolean
 not null default 'false';
