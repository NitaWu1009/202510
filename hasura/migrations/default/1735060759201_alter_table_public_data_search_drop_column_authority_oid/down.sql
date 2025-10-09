comment on column "public"."data_search"."authority_oid" is E'資料檢索';
alter table "public"."data_search" alter column "authority_oid" drop not null;
alter table "public"."data_search" add column "authority_oid" varchar;
