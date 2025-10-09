alter table "public"."audits" add column "is_deleted" boolean
 not null default 'false';
