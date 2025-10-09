alter table "public"."checklist_topic" drop constraint "checklist_topic_checklist_id_fkey",
  add constraint "checklist_topic_checklist_id_fkey"
  foreign key ("checklist_id")
  references "public"."checklist"
  ("id") on update restrict on delete restrict;
