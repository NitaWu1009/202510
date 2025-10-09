comment on column "public"."checklist_topic"."aspect" is E'查檢表大項';
alter table "public"."checklist_topic" alter column "aspect" drop not null;
alter table "public"."checklist_topic" add column "aspect" varchar;
