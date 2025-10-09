comment on column "public"."technical_inspection_entry"."fill_status" is E'技術檢驗表資料';
alter table "public"."technical_inspection_entry" alter column "fill_status" set default false;
alter table "public"."technical_inspection_entry" alter column "fill_status" drop not null;
alter table "public"."technical_inspection_entry" add column "fill_status" bool;
