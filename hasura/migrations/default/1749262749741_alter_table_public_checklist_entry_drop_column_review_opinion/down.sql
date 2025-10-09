comment on column "public"."checklist_entry"."review_opinion" is E'查檢表資料';
alter table "public"."checklist_entry" alter column "review_opinion" drop not null;
alter table "public"."checklist_entry" add column "review_opinion" json;
