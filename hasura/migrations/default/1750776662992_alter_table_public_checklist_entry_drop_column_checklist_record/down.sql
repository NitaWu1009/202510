comment on column "public"."checklist_entry"."checklist_record" is E'查檢表資料';
alter table "public"."checklist_entry" alter column "checklist_record" set default json_build_array();
alter table "public"."checklist_entry" alter column "checklist_record" drop not null;
alter table "public"."checklist_entry" add column "checklist_record" json;
