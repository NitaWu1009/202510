comment on column "public"."data_search"."central_oid" is E'資料檢索';
alter table "public"."data_search" alter column "central_oid" drop not null;
alter table "public"."data_search" add column "central_oid" varchar;
