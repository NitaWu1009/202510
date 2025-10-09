alter table "public"."audits" add column "is_active" boolean
 not null default 'true';
