comment on column "public"."checklist_item"."checklist_record" is E'查檢表小項';
alter table "public"."checklist_item" alter column "checklist_record" drop not null;
alter table "public"."checklist_item" add column "checklist_record" varchar;
