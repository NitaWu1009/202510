comment on column "public"."data_search"."level_id" is E'資料檢索';
alter table "public"."data_search"
  add constraint "data_search_level_id_fkey"
  foreign key (level_id)
  references "public"."phrases"
  (id) on update no action on delete no action;
alter table "public"."data_search" alter column "level_id" drop not null;
alter table "public"."data_search" add column "level_id" uuid;
