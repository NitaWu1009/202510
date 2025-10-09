comment on column "public"."data_search"."higher_oid" is E'資料檢索';
alter table "public"."data_search" alter column "higher_oid" drop not null;
alter table "public"."data_search" add column "higher_oid" varchar;
