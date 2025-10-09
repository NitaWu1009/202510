alter table "public"."auditor" add column "is_deleted" boolean
 not null default 'false';
