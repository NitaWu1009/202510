comment on column "public"."technical_inspection_entry"."technical_inspection_score" is E'技術檢驗表資料';
alter table "public"."technical_inspection_entry" alter column "technical_inspection_score" drop not null;
alter table "public"."technical_inspection_entry" add column "technical_inspection_score" varchar;
