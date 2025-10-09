alter table "public"."data_search" add column "doc_updated_at" timestamptz
 not null default now();
