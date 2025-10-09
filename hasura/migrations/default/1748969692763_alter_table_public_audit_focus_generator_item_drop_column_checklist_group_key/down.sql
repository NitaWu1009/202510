comment on column "public"."audit_focus_generator_item"."checklist_group_key" is E'稽核重點產製項目';
alter table "public"."audit_focus_generator_item" alter column "checklist_group_key" drop not null;
alter table "public"."audit_focus_generator_item" add column "checklist_group_key" varchar;
