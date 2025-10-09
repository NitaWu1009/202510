alter table "public"."checklist_item" drop constraint "checklist_item_topic_id_fkey",
  add constraint "checklist_item_topic_id_fkey"
  foreign key ("topic_id")
  references "public"."checklist_topic"
  ("id") on update cascade on delete cascade;
