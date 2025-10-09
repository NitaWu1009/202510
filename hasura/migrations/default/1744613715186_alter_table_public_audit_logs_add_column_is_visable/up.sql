alter table "public"."audit_logs" add column "is_visable" boolean
 not null default 'false';
