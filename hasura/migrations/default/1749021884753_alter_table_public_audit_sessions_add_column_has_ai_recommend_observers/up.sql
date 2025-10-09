alter table "public"."audit_sessions" add column "has_ai_recommend_observers" boolean
 not null default 'false';
