comment on column "public"."checklist_entry"."fill_status" is E'查檢表資料';
alter table "public"."checklist_entry" alter column "fill_status" set default false;
alter table "public"."checklist_entry" alter column "fill_status" drop not null;
alter table "public"."checklist_entry" add column "fill_status" bool;
