comment on column "public"."data_search"."authorities_2_id" is E'資料檢索';
alter table "public"."data_search" alter column "authorities_2_id" drop not null;
alter table "public"."data_search" add column "authorities_2_id" uuid;
