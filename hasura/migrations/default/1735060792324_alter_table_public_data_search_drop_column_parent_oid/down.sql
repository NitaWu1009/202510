comment on column "public"."data_search"."parent_oid" is E'資料檢索';
alter table "public"."data_search" alter column "parent_oid" drop not null;
alter table "public"."data_search" add column "parent_oid" varchar;
