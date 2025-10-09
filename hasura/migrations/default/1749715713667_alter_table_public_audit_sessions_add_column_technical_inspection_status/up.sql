alter table "public"."audit_sessions" add column "technical_inspection_status" boolean
 not null default 'False';
