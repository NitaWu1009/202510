alter table "public"."audit_sessions" add column "committees_review_opinion_fill_status" boolean
 not null default 'false';
