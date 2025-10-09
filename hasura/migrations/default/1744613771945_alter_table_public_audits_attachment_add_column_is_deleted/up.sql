alter table "public"."audits_attachment" add column "is_deleted" boolean
 not null default 'false';
