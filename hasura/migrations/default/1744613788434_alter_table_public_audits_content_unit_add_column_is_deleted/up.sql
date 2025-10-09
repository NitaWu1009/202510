alter table "public"."audits_content_unit" add column "is_deleted" boolean
 not null default 'false';
