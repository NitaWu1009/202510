comment on column "public"."data_search"."agency_id" is E'資料檢索';
alter table "public"."data_search"
  add constraint "data_search_agency_id_fkey"
  foreign key (agency_id)
  references "public"."phrases"
  (id) on update no action on delete no action;
alter table "public"."data_search" alter column "agency_id" drop not null;
alter table "public"."data_search" add column "agency_id" uuid;
